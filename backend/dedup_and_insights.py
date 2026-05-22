"""
One-time + on-demand utility:
  1. Deduplicates leads where multiple APNs share the same address
     (Maricopa County splits large complexes across parcels).
  2. Generates AI insights for all Priority Outreach leads.

Usage:
    cd backend && source venv/bin/activate && python dedup_and_insights.py
"""

import os
import sys
from pathlib import Path

BASE_DIR = Path(__file__).parent
os.chdir(BASE_DIR)
sys.path.insert(0, str(BASE_DIR))

from database import init_db, SessionLocal, Lead
from adaptive_scorer import blended_score
from scorer import recommend_action


def normalize_addr(addr: str) -> str:
    return " ".join((addr or "").lower().strip().split())


def run_dedup(db) -> int:
    all_leads = db.query(Lead).order_by(Lead.fit_score.desc()).all()

    # Group by normalized address
    groups: dict[str, list[Lead]] = {}
    for lead in all_leads:
        key = normalize_addr(lead.address)
        groups.setdefault(key, []).append(lead)

    merged_count = 0

    for key, group in groups.items():
        if len(group) < 2:
            continue

        # Primary = highest fit_score (already sorted desc)
        primary = group[0]
        duplicates = group[1:]

        # Merge: sum units + est_value, pick best tenure
        total_units = (primary.units or 0) + sum(d.units or 0 for d in duplicates)
        total_value = (primary.est_value or 0) + sum(d.est_value or 0 for d in duplicates)
        best_tenure = max(
            (l.ownership_tenure for l in group if l.ownership_tenure is not None),
            default=None
        )
        combined_apns = ", ".join(l.apn for l in group if l.apn)

        primary.units = total_units
        primary.est_value = total_value
        primary.price_per_unit = round(total_value / total_units, 0) if total_units else None
        primary.ownership_tenure = best_tenure
        primary.apn = combined_apns

        # Re-score with merged data
        lead_dict = {
            "units": primary.units,
            "year_built": primary.year_built,
            "ownership_tenure": primary.ownership_tenure,
            "price_per_unit": primary.price_per_unit,
            "on_market": primary.on_market,
            "master_meter_risk": primary.master_meter_risk,
            "submarket": primary.submarket,
            "days_on_market": primary.days_on_market,
            "price_reduction": primary.price_reduction,
        }
        score, _ = blended_score(lead_dict, db)
        primary.fit_score = score
        primary.recommended_action = recommend_action(
            score,
            on_market=primary.on_market or False,
            days_on_market=primary.days_on_market or 0,
        )

        # Delete duplicates (cascade feedback if any)
        for dup in duplicates:
            db.delete(dup)

        merged_count += 1

    db.commit()
    return merged_count


def run_insights(db) -> int:
    from insights import generate_insights_batch

    all_leads = db.query(Lead).filter(Lead.recommended_action == "Priority Outreach").all()

    lead_dicts = []
    for l in all_leads:
        lead_dicts.append({
            "id": l.id,
            "address": l.address,
            "units": l.units,
            "year_built": l.year_built,
            "price_per_unit": l.price_per_unit,
            "ownership_tenure": l.ownership_tenure,
            "owner_name": l.owner_name,
            "owner_address": l.owner_address,
            "master_meter_risk": l.master_meter_risk,
            "fit_score": l.fit_score,
            "recommended_action": l.recommended_action,
            "ai_insight": l.ai_insight,
        })

    def progress_cb(msg):
        print(f"  {msg}")

    return generate_insights_batch(lead_dicts, db, progress_cb=progress_cb)


if __name__ == "__main__":
    init_db()
    db = SessionLocal()
    try:
        print("=" * 52)
        print("Step 1: Deduplicating leads by address...")
        merged = run_dedup(db)
        remaining = db.query(Lead).count()
        print(f"  Merged {merged} duplicate address groups")
        print(f"  Leads remaining: {remaining:,}")

        print()
        print("Step 2: Generating AI insights for Priority Outreach leads...")
        generated = run_insights(db)
        print(f"  AI insights generated: {generated}")

        print()
        print("Step 3: Sample insights from top leads:")
        top = (
            db.query(Lead)
            .filter(Lead.ai_insight != None)
            .order_by(Lead.fit_score.desc())
            .limit(3)
            .all()
        )
        for i, l in enumerate(top, 1):
            print(f"\n  [{i}] {l.address} (score {l.fit_score:.0f})")
            print(f"      \"{l.ai_insight}\"")

        print()
        print("=" * 52)
        print("Done.")
    finally:
        db.close()
