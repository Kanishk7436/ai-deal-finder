import os
import requests
from urllib.parse import quote
from dotenv import load_dotenv

load_dotenv()
GOOGLE_MAPS_API_KEY = os.getenv("GOOGLE_MAPS_API_KEY", "")


def build_street_view_url(address: str, size: str = "400x300") -> str:
    encoded = quote(address)
    return (
        f"https://maps.googleapis.com/maps/api/streetview"
        f"?size={size}&location={encoded}&return_error_code=true&key={GOOGLE_MAPS_API_KEY}"
    )


def check_street_view_exists(address: str) -> bool:
    """Uses the Street View metadata API (free) to confirm an image exists."""
    try:
        resp = requests.get(
            "https://maps.googleapis.com/maps/api/streetview/metadata",
            params={"location": address, "key": GOOGLE_MAPS_API_KEY},
            timeout=5,
        )
        return resp.json().get("status") == "OK"
    except Exception:
        return False


def fetch_street_view_urls(leads: list[dict], db, progress_cb=None) -> int:
    """
    For each lead that lacks a cached street_view_url, call the Street View
    metadata API, store the URL in SQLite, and update the in-memory dict.
    Returns the count of newly fetched URLs.
    """
    from database import Lead

    if not GOOGLE_MAPS_API_KEY:
        if progress_cb:
            progress_cb("Street View skipped — GOOGLE_MAPS_API_KEY not set")
        return 0

    needs_photo = [l for l in leads if l.get("id") and not l.get("street_view_url")]
    total_leads = len(leads)
    fetched = 0

    if not needs_photo:
        already_cached = sum(1 for l in leads if l.get("street_view_url"))
        if progress_cb:
            progress_cb(f"Photos loaded: {already_cached}/{total_leads} (all cached)")
        return 0

    for lead in needs_photo:
        address = lead.get("address", "")
        if not address:
            continue
        try:
            url = build_street_view_url(address) if check_street_view_exists(address) else None
        except Exception:
            url = None

        lead["street_view_url"] = url
        db_lead = db.query(Lead).filter(Lead.id == lead["id"]).first()
        if db_lead:
            db_lead.street_view_url = url
        fetched += 1

        if progress_cb and fetched % 10 == 0:
            cached = sum(1 for l in leads if l.get("street_view_url"))
            progress_cb(f"Photos loaded: {cached}/{total_leads}")

    try:
        db.commit()
    except Exception:
        pass

    cached_total = sum(1 for l in leads if l.get("street_view_url"))
    if progress_cb:
        progress_cb(f"Photos loaded: {cached_total}/{total_leads}")

    return fetched
