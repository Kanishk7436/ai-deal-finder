import re
import pandas as pd
import random
from datetime import date
from rentcast import get_property_value


def _normalize_address(addr: str) -> str:
    """Lowercase, strip punctuation, collapse whitespace — for fuzzy CoStar matching."""
    s = addr.lower()
    s = re.sub(r"[^\w\s]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s

PHOENIX_SUBMARKETS = [
    "Tempe", "Mesa", "Chandler", "Gilbert", "Scottsdale",
    "Phoenix", "Glendale", "Peoria", "Surprise",
]

# Street name pools for realistic synthetic data
_STREET_NAMES = [
    "Apache Blvd", "University Dr", "Mill Ave", "Dobson Rd", "Gilbert Rd",
    "Alma School Rd", "McClintock Dr", "Rural Rd", "Price Rd", "Elliot Rd",
    "Warner Rd", "Ray Rd", "Chandler Blvd", "Baseline Rd", "Southern Ave",
    "Broadway Rd", "McDowell Rd", "Thomas Rd", "Indian School Rd", "Camelback Rd",
    "Greenway Pkwy", "Bell Rd", "Union Hills Dr", "Happy Valley Rd", "Peoria Ave",
]

_OWNER_FIRST = ["James", "Robert", "Michael", "David", "William", "Richard",
                "Joseph", "Thomas", "Charles", "Christopher"]
_OWNER_LAST = ["LLC", "Properties", "Holdings", "Investments", "Partners",
               "Capital", "Realty", "Ventures", "Group", "Trust"]


def _rand_apn() -> str:
    return f"{random.randint(100,999)}-{random.randint(10,99)}-{random.randint(100,999)}"


def _rand_owner() -> str:
    first = random.choice(_OWNER_FIRST)
    last = random.choice(_OWNER_LAST)
    return f"{first} {last}"


def generate_synthetic_leads(n: int = 200) -> list[dict]:
    random.seed(42)
    leads = []
    for _ in range(n):
        submarket = random.choice(PHOENIX_SUBMARKETS)
        street_num = random.randint(100, 9999)
        street = random.choice(_STREET_NAMES)
        address = f"{street_num} {street}, {submarket}, AZ"
        units = random.randint(50, 350)
        year_built = random.randint(1970, 2010)
        tenure_years = random.uniform(2, 25)
        sale_year = int(date.today().year - tenure_years)
        on_market = random.random() < 0.15
        master_meter = year_built < 1985 and random.random() < 0.4

        est_value = units * random.uniform(90_000, 200_000)
        price_per_unit = est_value / units

        leads.append({
            "apn": _rand_apn(),
            "address": address,
            "submarket": submarket,
            "units": units,
            "year_built": year_built,
            "owner_name": _rand_owner(),
            "owner_address": f"{random.randint(1,9999)} N Scottsdale Rd, Scottsdale, AZ 85251",
            "est_value": round(est_value, 0),
            "price_per_unit": round(price_per_unit, 0),
            "ownership_tenure": round(tenure_years, 1),
            "on_market": on_market,
            "master_meter_risk": master_meter,
        })
    return leads


def parse_maricopa_csv(filepath: str) -> list[dict]:
    """Parse an uploaded Maricopa County Assessor CSV export."""
    df = pd.read_csv(filepath, low_memory=False)
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]

    column_map = {
        "apn": ["apn", "parcel_number", "parcel_no"],
        "address": ["situs_address", "property_address", "address"],
        "units": ["units", "unit_count", "total_units"],
        "year_built": ["year_built", "yr_built", "construction_year"],
        "owner_name": ["owner_name", "owner", "taxpayer_name"],
        "owner_address": ["owner_address", "mailing_address", "taxpayer_address"],
        "est_value": ["total_value", "assessed_value", "market_value"],
    }

    normalized = {}
    for target, candidates in column_map.items():
        for c in candidates:
            if c in df.columns:
                normalized[target] = df[c]
                break

    result_df = pd.DataFrame(normalized)

    # Filter to multifamily (100+ units)
    if "units" in result_df.columns:
        result_df["units"] = pd.to_numeric(result_df["units"], errors="coerce")
        result_df = result_df[result_df["units"] >= 50]

    leads = result_df.to_dict("records")
    for lead in leads:
        lead.setdefault("on_market", False)
        lead.setdefault("master_meter_risk", False)
        lead.setdefault("ownership_tenure", 0)
        lead.setdefault("submarket", _detect_submarket(str(lead.get("address", ""))))

    return leads


def _detect_submarket(address: str) -> str:
    addr_upper = address.upper()
    for sub in PHOENIX_SUBMARKETS:
        if sub.upper() in addr_upper:
            return sub
    return "Phoenix"


def _apply_costar_data(leads: list[dict]) -> None:
    """Cross-reference leads against CoStar listings stored in DB and apply on-market metadata."""
    try:
        from database import SessionLocal, CoStarListing
        db = SessionLocal()
        try:
            listings = db.query(CoStarListing).all()
            costar_map = {l.address_normalized: l for l in listings}
            for lead in leads:
                norm = _normalize_address(lead.get("address", ""))
                cs = costar_map.get(norm)
                if cs:
                    lead["on_market"] = True
                    lead["list_price"] = cs.list_price
                    lead["costar_list_date"] = cs.list_date
                    lead["days_on_market"] = cs.days_on_market
                    lead["price_reduction"] = cs.price_reduction
                # If no CoStar match, keep whatever on_market value was generated
        finally:
            db.close()
    except Exception:
        pass  # CoStar table may not exist yet — graceful no-op


def run_pipeline(
    filters: dict,
    use_synthetic: bool = True,
    csv_path: str = None,
    progress_cb=None,
) -> list[dict]:
    from adaptive_scorer import blended_score
    from scorer import recommend_action

    def emit(msg: str):
        if progress_cb:
            progress_cb(msg)

    emit("Pulling Maricopa County data...")
    if csv_path:
        raw_leads = parse_maricopa_csv(csv_path)
    else:
        raw_leads = generate_synthetic_leads(300)

    # Apply any CoStar data stored from previous uploads before filtering
    _apply_costar_data(raw_leads)

    emit("Applying buy box filters...")
    min_units = filters.get("min_units", 100)
    max_units = filters.get("max_units", 9999)
    min_year = filters.get("min_year", 1979)
    max_year = filters.get("max_year", 2005)
    min_ppu = filters.get("min_ppu", 100_000)
    max_ppu = filters.get("max_ppu", 175_000)
    submarkets = filters.get("submarkets", [])
    market_filter = filters.get("market_filter", "off_market")
    min_score = filters.get("min_score", 0)

    filtered = []
    for lead in raw_leads:
        try:
            units = int(lead.get("units") or 0)
            year = int(lead.get("year_built") or 0)
            ppu = float(lead.get("price_per_unit") or 0)
            sub = lead.get("submarket", "")
            on_market = bool(lead.get("on_market", False))

            if units < min_units or units > max_units:
                continue
            if year < min_year or year > max_year:
                continue
            if ppu < min_ppu or ppu > max_ppu:
                continue
            if submarkets and sub not in submarkets:
                continue
            if market_filter == "off_market" and on_market:
                continue
            if market_filter == "on_market" and not on_market:
                continue

            filtered.append(lead)
        except (TypeError, ValueError):
            continue

    emit(f"Fetching RentCast comps for {len(filtered)} properties...")
    for lead in filtered[:50]:
        try:
            rv = get_property_value(lead.get("address", ""))
            if rv.get("est_value"):
                lead["est_value"] = rv["est_value"]
                units = lead.get("units", 1) or 1
                lead["price_per_unit"] = round(rv["est_value"] / units, 0)
        except Exception:
            pass

    emit("Scoring properties...")
    scored = []
    for lead in filtered:
        score, breakdown = blended_score(lead)
        lead["fit_score"] = score
        lead["score_breakdown"] = breakdown
        lead["recommended_action"] = recommend_action(
            score,
            on_market=bool(lead.get("on_market", False)),
            days_on_market=lead.get("days_on_market") or 0,
        )

        if score >= min_score:
            scored.append(lead)

    scored.sort(key=lambda x: x["fit_score"], reverse=True)

    emit(f"Pipeline complete — {len(scored)} leads found")
    return scored
