import os
import requests
from dotenv import load_dotenv

load_dotenv()
RENTCAST_API_KEY = os.getenv("RENTCAST_API_KEY", "")
BASE_URL = "https://api.rentcast.io/v1"


def get_property_value(address: str) -> dict:
    if not RENTCAST_API_KEY:
        return {"est_value": None, "rent_estimate": None, "source": "no_api_key"}

    headers = {"X-Api-Key": RENTCAST_API_KEY, "accept": "application/json"}
    try:
        resp = requests.get(
            f"{BASE_URL}/avm/value",
            params={"address": address},
            headers=headers,
            timeout=10,
        )
        resp.raise_for_status()
        data = resp.json()
        return {
            "est_value": data.get("price"),
            "price_low": data.get("priceLow"),
            "price_high": data.get("priceHigh"),
            "source": "rentcast",
        }
    except requests.RequestException as e:
        return {"est_value": None, "error": str(e), "source": "rentcast_error"}


def get_rent_estimate(address: str, property_type: str = "Apartment") -> dict:
    if not RENTCAST_API_KEY:
        return {"rent_estimate": None, "source": "no_api_key"}

    headers = {"X-Api-Key": RENTCAST_API_KEY, "accept": "application/json"}
    try:
        resp = requests.get(
            f"{BASE_URL}/avm/rent/long-term",
            params={"address": address, "propertyType": property_type},
            headers=headers,
            timeout=10,
        )
        resp.raise_for_status()
        data = resp.json()
        return {
            "rent_estimate": data.get("rent"),
            "rent_low": data.get("rentRangeLow"),
            "rent_high": data.get("rentRangeHigh"),
            "source": "rentcast",
        }
    except requests.RequestException as e:
        return {"rent_estimate": None, "error": str(e), "source": "rentcast_error"}
