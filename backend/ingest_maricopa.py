"""
Maricopa County real data ingestion script.

Reads the three official county files, joins on APN, applies buy-box
pre-filters (year >= 1979, units >= 100), runs the existing scoring
model, and replaces all leads in SQLite with the real properties.

Usage:
    cd backend && source venv/bin/activate && python ingest_maricopa.py
"""

import sys
import os
from datetime import date, datetime
from pathlib import Path

import pandas as pd

# ── Paths ──────────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"

AM_FILE = DATA_DIR / "Apartment_Master" / "Data" / "Apartment_Master.txt"
SA_FILE = DATA_DIR / "Sales_Affidavits" / "Data" / "R102_ST42025_Last.txt"
RR_FILE = DATA_DIR / "Rental_Registration" / "Data" / "R097_2027.txt"

# ── Field positions in Apartment Master (0-indexed, no header) ─────────────
AM_COLS = {
    "apn":           1,
    "property_name": 2,
    "use_code":      3,
    "est_value":     5,
    # unit type counts
    "units_studio":  9,
    "units_1br":    10,
    "units_2br":    11,
    "units_3br":    12,
    "units_4br":    13,
    "year_built":   24,
    "address":      25,
    "suite":        26,
    "city":         27,
    "zip":          28,
    "owner_name":   29,
    "owner_addr1":  31,
    "owner_city":   33,
    "owner_state":  34,
    "owner_zip":    35,
    "total_units":  38,
}

PHOENIX_MSA_CITIES = {
    "PHOENIX", "SCOTTSDALE", "TEMPE", "MESA", "CHANDLER", "GILBERT",
    "GLENDALE", "PEORIA", "SURPRISE", "AVONDALE", "GOODYEAR", "BUCKEYE",
    "TOLLESON", "LITCHFIELD PARK", "EL MIRAGE", "SUN CITY", "YOUNGTOWN",
    "PARADISE VALLEY", "FOUNTAIN HILLS", "CAVE CREEK", "CAREFREE",
    "QUEEN CREEK", "MARICOPA", "APACHE JUNCTION",
}

SUBMARKET_MAP = {
    "AVONDALE": "Phoenix", "TOLLESON": "Phoenix", "GOODYEAR": "Peoria",
    "BUCKEYE": "Peoria", "EL MIRAGE": "Glendale", "SUN CITY": "Peoria",
    "YOUNGTOWN": "Glendale", "PARADISE VALLEY": "Scottsdale",
    "FOUNTAIN HILLS": "Scottsdale", "CAVE CREEK": "Scottsdale",
    "CAREFREE": "Scottsdale", "QUEEN CREEK": "Gilbert",
    "APACHE JUNCTION": "Mesa", "MARICOPA": "Chandler",
    "LITCHFIELD PARK": "Peoria",
}


def _load_apartment_master() -> pd.DataFrame:
    print("Loading Apartment Master...", end=" ", flush=True)
    df = pd.read_csv(
        AM_FILE, sep="|", header=None, dtype=str,
        encoding="latin-1", engine="python", on_bad_lines="skip",
    )
    print(f"{len(df):,} rows")
    return df


def _load_sales_affidavits() -> pd.DataFrame:
    print("Loading Sales Affidavits...", end=" ", flush=True)
    df = pd.read_csv(
        SA_FILE, sep="|", dtype=str,
        encoding="latin-1", engine="python", on_bad_lines="skip",
    )
    print(f"{len(df):,} rows")
    return df


def _load_rental_registration() -> set:
    """Returns set of APNs that appear in the rental registration file."""
    print("Loading Rental Registration...", end=" ", flush=True)
    df = pd.read_csv(
        RR_FILE, sep="|", header=None, dtype=str,
        encoding="latin-1", engine="python", on_bad_lines="skip",
    )
    # Field [10] = active flag (Y/N); keep all registered regardless of status
    apns = set(df[0].dropna().str.strip().tolist())
    print(f"{len(df):,} rows, {len(apns):,} unique APNs")
    return apns


def _parse_sale_date(mmyyyy: str) -> date | None:
    """Parse MMYYYY string → date. Returns None on failure."""
    try:
        s = str(mmyyyy).strip().zfill(6)
        month = int(s[:2])
        year = int(s[2:])
        if year < 1900 or year > date.today().year:
            return None
        if month < 1 or month > 12:
            month = 1
        return date(year, month, 1)
    except (ValueError, TypeError):
        return None


def _tenure_years(sale_date: date | None) -> float | None:
    if sale_date is None:
        return None
    delta = date.today() - sale_date
    return round(delta.days / 365.25, 1)


def _clean_str(v) -> str | None:
    if pd.isna(v) or str(v).strip() in ("", "nan", "NaN"):
        return None
    return str(v).strip().title()


def _clean_int(v) -> int | None:
    try:
        return int(float(str(v).replace(",", "").strip()))
    except (ValueError, TypeError):
        return None


def _clean_float(v) -> float | None:
    try:
        return float(str(v).replace(",", "").strip())
    except (ValueError, TypeError):
        return None


def _submarket(city_raw: str | None) -> str:
    if not city_raw:
        return "Phoenix"
    city = city_raw.strip().upper()
    # Direct match to submarket list
    canonical = city.title()
    known = {"Tempe", "Mesa", "Chandler", "Gilbert", "Scottsdale",
             "Phoenix", "Glendale", "Peoria", "Surprise"}
    if canonical in known:
        return canonical
    # Map nearby cities
    mapped = SUBMARKET_MAP.get(city)
    if mapped:
        return mapped
    # In Phoenix MSA but unmapped → Phoenix
    if city in PHOENIX_MSA_CITIES:
        return "Phoenix"
    return city.title()


def build_leads() -> list[dict]:
    am_raw = _load_apartment_master()
    sa_raw = _load_sales_affidavits()
    rr_apns = _load_rental_registration()

    # ── Build Sales Affidavits lookup: APN → most recent sale row ──────────
    # File is named "Last" but has 911,351 rows vs 911,350 unique APNs
    # (one near-duplicate); keep the latest by date
    print("Building sales lookup...", end=" ", flush=True)
    sa_raw["_date_parsed"] = sa_raw["SALEDATE_MMYYYY"].apply(_parse_sale_date)
    # Sort desc so first occurrence per APN is the most recent sale
    sa_raw_sorted = sa_raw.sort_values("_date_parsed", ascending=False)
    sa = sa_raw_sorted.drop_duplicates(subset="PARCELNUMBER", keep="first")
    sa = sa.set_index("PARCELNUMBER")
    print(f"{len(sa):,} unique parcels")

    # ── Process Apartment Master ────────────────────────────────────────────
    print("Processing Apartment Master...", end=" ", flush=True)

    leads = []
    skipped_units = 0
    skipped_year = 0
    skipped_no_addr = 0

    for _, row in am_raw.iterrows():
        def get(field_idx):
            try:
                return row.iloc[field_idx]
            except IndexError:
                return None

        apn = _clean_str(get(AM_COLS["apn"]))
        if not apn:
            continue
        apn = apn.upper().strip()

        # Total units — prefer field 38, fall back to summing unit types
        total_units = _clean_int(get(AM_COLS["total_units"]))
        if not total_units or total_units <= 0:
            unit_fields = [AM_COLS[k] for k in ("units_studio", "units_1br", "units_2br", "units_3br", "units_4br")]
            unit_sum = sum(_clean_int(get(f)) or 0 for f in unit_fields)
            total_units = unit_sum if unit_sum > 0 else None

        if not total_units or total_units < 100:
            skipped_units += 1
            continue

        year_built = _clean_int(get(AM_COLS["year_built"]))
        if not year_built or year_built < 1979:
            skipped_year += 1
            continue

        street = _clean_str(get(AM_COLS["address"]))
        city_raw = _clean_str(get(AM_COLS["city"]))
        if not street:
            skipped_no_addr += 1
            continue

        city_str = (city_raw or "").strip().upper()
        zip_code = _clean_str(get(AM_COLS["zip"]))
        full_address = f"{street}, {city_raw or 'Phoenix'}, AZ {zip_code or ''}".strip(", ")

        est_value = _clean_float(get(AM_COLS["est_value"]))
        price_per_unit = round(est_value / total_units, 0) if est_value and total_units else None

        owner_name_am = _clean_str(get(AM_COLS["owner_name"]))
        owner_addr1_am = _clean_str(get(AM_COLS["owner_addr1"]))
        owner_city_am = _clean_str(get(AM_COLS["owner_city"]))
        owner_state_am = _clean_str(get(AM_COLS["owner_state"]))
        owner_zip_am = _clean_str(get(AM_COLS["owner_zip"]))

        owner_addr_full_am = None
        if owner_addr1_am:
            parts = [owner_addr1_am, owner_city_am, owner_state_am, owner_zip_am]
            owner_addr_full_am = ", ".join(p for p in parts if p)

        # ── Enrich from Sales Affidavits ────────────────────────────────
        ownership_tenure = None
        owner_name = owner_name_am
        owner_address = owner_addr_full_am
        sale_price = None

        if apn in sa.index:
            sa_row = sa.loc[apn]
            sale_date = sa_row["_date_parsed"]
            ownership_tenure = _tenure_years(sale_date)

            sale_price_raw = _clean_float(sa_row.get("SALEPRICE"))
            if sale_price_raw and sale_price_raw > 0:
                sale_price = sale_price_raw

            grantee = _clean_str(sa_row.get("GRANTEEOWNERNAME"))
            if grantee:
                owner_name = grantee

            g_addr1 = _clean_str(sa_row.get("GRANTEEADDRESSLINE1"))
            g_addr2 = _clean_str(sa_row.get("GRANTEEADDRESSLINE2"))
            g_city  = _clean_str(sa_row.get("GRANTEECITY"))
            g_state = _clean_str(sa_row.get("GRANTEESTATE"))
            g_zip   = _clean_str(sa_row.get("GRANTEEZIP"))
            if g_addr1:
                parts = [p for p in [g_addr1, g_addr2, g_city, g_state, g_zip] if p]
                owner_address = ", ".join(parts)

        master_meter_risk = bool(year_built and year_built < 1985)

        leads.append({
            "apn": apn,
            "address": full_address,
            "submarket": _submarket(city_raw),
            "units": total_units,
            "year_built": year_built,
            "owner_name": owner_name,
            "owner_address": owner_address,
            "est_value": est_value,
            "price_per_unit": price_per_unit,
            "ownership_tenure": ownership_tenure,
            "on_market": False,
            "master_meter_risk": master_meter_risk,
        })

    print(f"{len(leads):,} passed filters  "
          f"(skipped: {skipped_units} <100 units, {skipped_year} pre-1979, {skipped_no_addr} no address)")
    return leads


def ingest():
    # Make sure DB is initialised before importing anything that touches it
    os.chdir(BASE_DIR)
    sys.path.insert(0, str(BASE_DIR))

    from database import init_db, SessionLocal, Lead
    from adaptive_scorer import blended_score
    from scorer import recommend_action

    init_db()

    leads = build_leads()
    if not leads:
        print("No leads to ingest. Check file paths and filters.")
        return

    # Score every lead
    print(f"Scoring {len(leads):,} leads...", end=" ", flush=True)
    for lead in leads:
        score, breakdown = blended_score(lead)
        lead["fit_score"] = score
        lead["score_breakdown"] = breakdown
        lead["recommended_action"] = recommend_action(
            score,
            on_market=lead.get("on_market", False),
            days_on_market=lead.get("days_on_market") or 0,
        )
    print("done")

    # Wipe existing leads and insert real data
    print("Replacing database leads...", end=" ", flush=True)
    db = SessionLocal()
    try:
        db.query(Lead).delete()
        db.commit()

        for lead in leads:
            db.add(Lead(
                apn=lead["apn"],
                address=lead["address"],
                submarket=lead["submarket"],
                units=lead["units"],
                year_built=lead["year_built"],
                owner_name=lead["owner_name"],
                owner_address=lead["owner_address"],
                est_value=lead["est_value"],
                price_per_unit=lead["price_per_unit"],
                ownership_tenure=lead["ownership_tenure"],
                on_market=lead["on_market"],
                master_meter_risk=lead["master_meter_risk"],
                fit_score=lead["fit_score"],
                recommended_action=lead["recommended_action"],
            ))
        db.commit()
    finally:
        db.close()
    print("done")

    # Summary
    scores = [l["fit_score"] for l in leads]
    priority = sum(1 for l in leads if l["recommended_action"] == "Priority Outreach")
    monitor  = sum(1 for l in leads if l["recommended_action"] == "Monitor")
    with_tenure = sum(1 for l in leads if l["ownership_tenure"] is not None)
    long_hold   = sum(1 for l in leads if (l["ownership_tenure"] or 0) >= 10)

    print()
    print("=" * 52)
    print(f"  Real Maricopa County leads loaded: {len(leads):>6,}")
    print(f"  Avg fit score:                     {sum(scores)/len(scores):>6.1f}")
    print(f"  Priority Outreach (70+):            {priority:>6,}")
    print(f"  Monitor (50–69):                    {monitor:>6,}")
    print(f"  With known ownership tenure:        {with_tenure:>6,}")
    print(f"  Long-hold owners (10+ years):       {long_hold:>6,}")
    print("=" * 52)
    print()
    print("Run the app and hit 'Run Pipeline' or refresh the dashboard to see results.")


if __name__ == "__main__":
    ingest()
