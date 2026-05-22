"""
Demo data seeder — populates the database with 30 synthetic Phoenix MSA
multifamily leads so the app is fully functional without the real
Maricopa County assessor files.

Usage:
    cd backend && source venv/bin/activate && python seed_demo.py
"""

import os, sys
from pathlib import Path

os.chdir(Path(__file__).parent)
sys.path.insert(0, str(Path(__file__).parent))

from database import init_db, SessionLocal, Lead
from adaptive_scorer import blended_score
from scorer import recommend_action

DEMO_LEADS = [
    {"address": "1440 E Broadway Rd, Tempe, AZ 85282",       "submarket": "Tempe",      "units": 312, "year_built": 1983, "owner_name": "Broadway Tempe Holdings LLC",    "owner_address": "233 S Wacker Dr, Chicago, IL 60606",       "est_value": 42_000_000, "ownership_tenure": 14.2, "master_meter_risk": True},
    {"address": "995 E Baseline Rd, Tempe, AZ 85283",         "submarket": "Tempe",      "units": 370, "year_built": 1986, "owner_name": "Tempe 370 LLC",                   "owner_address": "1 Market St, San Francisco, CA 94105",      "est_value": 55_000_000, "ownership_tenure": 22.1, "master_meter_risk": False},
    {"address": "4800 S Mill Ave, Tempe, AZ 85282",           "submarket": "Tempe",      "units": 248, "year_built": 1991, "owner_name": "Mill Avenue Properties Trust",    "owner_address": "350 Park Ave, New York, NY 10022",          "est_value": 36_000_000, "ownership_tenure": 11.5, "master_meter_risk": False},
    {"address": "2121 S Greenfield Rd, Mesa, AZ 85202",       "submarket": "Mesa",       "units": 196, "year_built": 1988, "owner_name": "Greenfield Mesa Partners LLC",    "owner_address": "200 S Biscayne Blvd, Miami, FL 33131",      "est_value": 26_500_000, "ownership_tenure": 8.3,  "master_meter_risk": True},
    {"address": "1550 W Baseline Rd, Mesa, AZ 85202",         "submarket": "Mesa",       "units": 412, "year_built": 1996, "owner_name": "Desert Sun Residential LLC",      "owner_address": "500 Boylston St, Boston, MA 02116",         "est_value": 67_000_000, "ownership_tenure": 16.8, "master_meter_risk": False},
    {"address": "3300 S Price Rd, Chandler, AZ 85248",        "submarket": "Chandler",   "units": 288, "year_built": 2001, "owner_name": "Price Chandler Ventures LLC",     "owner_address": "330 Madison Ave, New York, NY 10017",       "est_value": 51_000_000, "ownership_tenure": 12.4, "master_meter_risk": False},
    {"address": "1100 W Chandler Blvd, Chandler, AZ 85224",   "submarket": "Chandler",   "units": 160, "year_built": 1984, "owner_name": "Chandler Blvd Holdings Trust",    "owner_address": "227 W Monroe St, Chicago, IL 60606",        "est_value": 20_800_000, "ownership_tenure": 18.6, "master_meter_risk": True},
    {"address": "2550 W Ray Rd, Chandler, AZ 85224",          "submarket": "Chandler",   "units": 336, "year_built": 1999, "owner_name": "Ray Road Partners LP",            "owner_address": "101 California St, San Francisco, CA 94111","est_value": 57_000_000, "ownership_tenure": 9.7,  "master_meter_risk": False},
    {"address": "875 N Gilbert Rd, Gilbert, AZ 85234",        "submarket": "Gilbert",    "units": 130, "year_built": 1986, "owner_name": "Orchard Gilbert Realty LLC",      "owner_address": "1201 N Market St, Wilmington, DE 19801",    "est_value": 18_200_000, "ownership_tenure": 13.9, "master_meter_risk": True},
    {"address": "150 E Warner Rd, Gilbert, AZ 85296",         "submarket": "Gilbert",    "units": 504, "year_built": 2000, "owner_name": "Warner Ranch Apartments LLC",     "owner_address": "600 Travis St, Houston, TX 77002",          "est_value": 89_000_000, "ownership_tenure": 6.2,  "master_meter_risk": False},
    {"address": "3900 N Scottsdale Rd, Scottsdale, AZ 85251", "submarket": "Scottsdale", "units": 224, "year_built": 1979, "owner_name": "Old Town Scottsdale Partners",    "owner_address": "1801 California St, Denver, CO 80202",      "est_value": 38_500_000, "ownership_tenure": 21.3, "master_meter_risk": True},
    {"address": "7500 E McCormick Pkwy, Scottsdale, AZ 85258","submarket": "Scottsdale", "units": 180, "year_built": 1994, "owner_name": "McCormick Scottsdale LLC",        "owner_address": "123 N Wacker Dr, Chicago, IL 60606",        "est_value": 34_200_000, "ownership_tenure": 7.8,  "master_meter_risk": False},
    {"address": "5350 W Peoria Ave, Glendale, AZ 85302",      "submarket": "Glendale",   "units": 276, "year_built": 1987, "owner_name": "Peoria Avenue Investments LLC",  "owner_address": "400 S Hope St, Los Angeles, CA 90071",      "est_value": 32_000_000, "ownership_tenure": 15.1, "master_meter_risk": True},
    {"address": "6800 N 43rd Ave, Glendale, AZ 85301",        "submarket": "Glendale",   "units": 148, "year_built": 1981, "owner_name": "43rd Avenue Properties Trust",   "owner_address": "3 World Trade Ctr, New York, NY 10007",     "est_value": 16_300_000, "ownership_tenure": 19.4, "master_meter_risk": True},
    {"address": "8900 W Peoria Ave, Peoria, AZ 85345",        "submarket": "Peoria",     "units": 320, "year_built": 1997, "owner_name": "Peoria West Holdings LLC",        "owner_address": "222 W Adams St, Chicago, IL 60606",         "est_value": 52_800_000, "ownership_tenure": 10.2, "master_meter_risk": False},
    {"address": "11175 W Roosevelt St, Avondale, AZ 85323",   "submarket": "Phoenix",    "units": 384, "year_built": 1995, "owner_name": "Roosevelt West Partners LLC",     "owner_address": "100 N LaSalle St, Chicago, IL 60602",       "est_value": 58_000_000, "ownership_tenure": 5.6,  "master_meter_risk": False},
    {"address": "4400 W Thunderbird Rd, Phoenix, AZ 85053",   "submarket": "Phoenix",    "units": 256, "year_built": 1985, "owner_name": "Thunderbird Phoenix LLC",         "owner_address": "2929 Allen Pkwy, Houston, TX 77019",        "est_value": 29_500_000, "ownership_tenure": 17.2, "master_meter_risk": True},
    {"address": "2020 W Indian School Rd, Phoenix, AZ 85015", "submarket": "Phoenix",    "units": 200, "year_built": 1980, "owner_name": "Indian School Realty Trust",      "owner_address": "10 S Dearborn St, Chicago, IL 60603",       "est_value": 22_000_000, "ownership_tenure": 23.5, "master_meter_risk": True},
    {"address": "16th St & Camelback, Phoenix, AZ 85016",     "submarket": "Phoenix",    "units": 440, "year_built": 2003, "owner_name": "Camelback Corridor Apts LLC",     "owner_address": "701 Brickell Ave, Miami, FL 33131",         "est_value": 79_200_000, "ownership_tenure": 8.9,  "master_meter_risk": False},
    {"address": "3131 N 7th Ave, Phoenix, AZ 85013",          "submarket": "Phoenix",    "units": 168, "year_built": 1982, "owner_name": "7th Avenue Investments LLC",      "owner_address": "1 Penn Plaza, New York, NY 10119",          "est_value": 19_800_000, "ownership_tenure": 20.7, "master_meter_risk": True},
    {"address": "1010 E University Dr, Tempe, AZ 85281",      "submarket": "Tempe",      "units": 112, "year_built": 1979, "owner_name": "University Drive Partners LLC",   "owner_address": "311 S Wacker Dr, Chicago, IL 60606",        "est_value": 14_000_000, "ownership_tenure": 24.8, "master_meter_risk": True},
    {"address": "9200 E Baseline Rd, Mesa, AZ 85209",         "submarket": "Mesa",       "units": 352, "year_built": 2002, "owner_name": "East Baseline Holdings LP",       "owner_address": "600 Anton Blvd, Costa Mesa, CA 92626",      "est_value": 61_000_000, "ownership_tenure": 11.1, "master_meter_risk": False},
    {"address": "500 N Dobson Rd, Mesa, AZ 85201",            "submarket": "Mesa",       "units": 240, "year_built": 1989, "owner_name": "Dobson Road Properties LLC",      "owner_address": "1 N Wacker Dr, Chicago, IL 60606",          "est_value": 31_200_000, "ownership_tenure": 14.7, "master_meter_risk": True},
    {"address": "7200 W Bell Rd, Peoria, AZ 85382",           "submarket": "Peoria",     "units": 192, "year_built": 1993, "owner_name": "Bell Road Peoria Trust",          "owner_address": "300 N LaSalle St, Chicago, IL 60654",       "est_value": 28_800_000, "ownership_tenure": 9.3,  "master_meter_risk": False},
    {"address": "4200 N Dysart Rd, Goodyear, AZ 85395",       "submarket": "Peoria",     "units": 268, "year_built": 1998, "owner_name": "West Valley Residential LLC",     "owner_address": "600 B St, San Diego, CA 92101",             "est_value": 40_200_000, "ownership_tenure": 7.4,  "master_meter_risk": False},
    {"address": "15100 N Hayden Rd, Scottsdale, AZ 85260",    "submarket": "Scottsdale", "units": 296, "year_built": 2004, "owner_name": "North Scottsdale Ventures LLC",   "owner_address": "555 Mission St, San Francisco, CA 94105",   "est_value": 63_000_000, "ownership_tenure": 4.1,  "master_meter_risk": False},
    {"address": "2800 S Alma School Rd, Mesa, AZ 85210",      "submarket": "Mesa",       "units": 144, "year_built": 1984, "owner_name": "Alma School Partners Trust",      "owner_address": "200 Vesey St, New York, NY 10281",          "est_value": 17_280_000, "ownership_tenure": 16.3, "master_meter_risk": True},
    {"address": "6600 S McClintock Dr, Tempe, AZ 85283",      "submarket": "Tempe",      "units": 480, "year_built": 1990, "owner_name": "McClintock South Holdings LLC",   "owner_address": "71 S Wacker Dr, Chicago, IL 60606",         "est_value": 76_800_000, "ownership_tenure": 12.9, "master_meter_risk": False},
    {"address": "1313 N 2nd St, Phoenix, AZ 85004",           "submarket": "Phoenix",    "units": 120, "year_built": 1981, "owner_name": "Downtown Phoenix Partners LLC",   "owner_address": "150 N Michigan Ave, Chicago, IL 60601",     "est_value": 15_600_000, "ownership_tenure": 18.0, "master_meter_risk": True},
    {"address": "3050 W Agua Fria Fwy, Phoenix, AZ 85027",    "submarket": "Phoenix",    "units": 512, "year_built": 2000, "owner_name": "Biscayne Bay Partners LP",        "owner_address": "1221 Brickell Ave, Miami, FL 33131",        "est_value": 92_000_000, "ownership_tenure": 6.8,  "master_meter_risk": False},
]


def seed():
    init_db()
    db = SessionLocal()
    try:
        existing = db.query(Lead).count()
        if existing > 0:
            print(f"Database already has {existing} leads. Skipping seed.")
            print("To re-seed, delete backend/everest.db first.")
            return

        print(f"Seeding {len(DEMO_LEADS)} demo leads...", end=" ", flush=True)
        for i, data in enumerate(DEMO_LEADS):
            apn = f"DEMO-{i+1:04d}"
            price_per_unit = round(data["est_value"] / data["units"], 0) if data["units"] else None

            lead_dict = {
                "apn": apn,
                "units": data["units"],
                "year_built": data["year_built"],
                "ownership_tenure": data["ownership_tenure"],
                "price_per_unit": price_per_unit,
                "on_market": False,
                "master_meter_risk": data["master_meter_risk"],
                "submarket": data["submarket"],
                "days_on_market": None,
                "price_reduction": False,
            }
            score, _ = blended_score(lead_dict, db)
            action = recommend_action(score, on_market=False, days_on_market=0)

            db.add(Lead(
                apn=apn,
                address=data["address"],
                submarket=data["submarket"],
                units=data["units"],
                year_built=data["year_built"],
                owner_name=data["owner_name"],
                owner_address=data["owner_address"],
                est_value=data["est_value"],
                price_per_unit=price_per_unit,
                ownership_tenure=data["ownership_tenure"],
                on_market=False,
                master_meter_risk=data["master_meter_risk"],
                fit_score=score,
                recommended_action=action,
            ))

        db.commit()
        print("done")

        priority = db.query(Lead).filter(Lead.recommended_action == "Priority Outreach").count()
        monitor  = db.query(Lead).filter(Lead.recommended_action == "Monitor").count()
        print()
        print("=" * 48)
        print(f"  Demo leads loaded:        {len(DEMO_LEADS):>6}")
        print(f"  Priority Outreach (70+):  {priority:>6}")
        print(f"  Monitor (50-69):          {monitor:>6}")
        print("=" * 48)
        print()
        print("Run: uvicorn main:app --reload --port 8000")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
