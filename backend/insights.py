"""
AI deal insight generation via Anthropic Claude API.
Generates a one-sentence acquisition rationale for Priority Outreach leads.
"""

import os
import time
from dotenv import load_dotenv

load_dotenv()

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")

SYSTEM_PROMPT = (
    "You are an AI acquisitions analyst specializing in value-add multifamily real estate in the "
    "Phoenix MSA. You target garden-style apartments, 100+ units, built 1979-2005. Best comparable "
    "deals: Tempe 2-Pack (472 units, 1981/84, 66% IRR), Biscayne Bay (512 units, 2000, 43% IRR), "
    "Orchard on Gilbert (130 units, 1986). Key signals: long ownership tenure, out-of-state owners, "
    "value-add potential, off-market. Write ONE sentence max 25 words explaining why this specific "
    "property is a good acquisition lead. Be direct, specific, use the actual data. No fluff."
)


def _build_user_prompt(lead: dict) -> str:
    owner_address = lead.get("owner_address") or ""
    # Extract city/state from owner_address (last two comma-separated parts)
    parts = [p.strip() for p in owner_address.split(",") if p.strip()]
    if len(parts) >= 2:
        owner_city_state = ", ".join(parts[-2:])
    elif parts:
        owner_city_state = parts[-1]
    else:
        owner_city_state = "unknown location"

    tenure = lead.get("ownership_tenure")
    tenure_str = f"{tenure} years" if tenure else "unknown tenure"
    ppu = lead.get("price_per_unit")
    ppu_str = f"${int(ppu):,}" if ppu else "unknown"

    return (
        f"Property: {lead.get('address')}, {lead.get('units')} units, "
        f"built {lead.get('year_built')}, {ppu_str}/unit, "
        f"owned {tenure_str} by {lead.get('owner_name') or 'unknown owner'} "
        f"based in {owner_city_state}. "
        f"Master meter risk: {'Yes' if lead.get('master_meter_risk') else 'No'}. "
        f"Score: {lead.get('fit_score', 0):.0f}."
    )


def generate_insight(lead: dict) -> str | None:
    if not ANTHROPIC_API_KEY:
        return None
    try:
        import anthropic
        client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
        msg = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=60,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": _build_user_prompt(lead)}],
        )
        return msg.content[0].text.strip().strip('"')
    except Exception as e:
        print(f"  [insight error] {e}")
        return None


def generate_insights_batch(leads: list[dict], db, progress_cb=None) -> int:
    """
    Generate ai_insight for all Priority Outreach leads that don't have one yet.
    Processes in batches of 10 with 1s delay between batches.
    Updates Lead rows in-place and commits to db.
    Returns count of insights generated.
    """
    if not ANTHROPIC_API_KEY:
        if progress_cb:
            progress_cb("AI insights skipped — ANTHROPIC_API_KEY not set")
        return 0

    from database import Lead as LeadModel

    targets = [l for l in leads if l.get("recommended_action") == "Priority Outreach"]
    if not targets:
        return 0

    # Only generate for leads that don't have an insight yet
    ids_needing = []
    for l in targets:
        row = db.query(LeadModel).filter(LeadModel.id == l["id"]).first()
        if row and not row.ai_insight:
            ids_needing.append(l["id"])

    if not ids_needing:
        if progress_cb:
            progress_cb("AI insights: all Priority Outreach leads already have insights")
        return 0

    id_to_lead = {l["id"]: l for l in targets}
    generated = 0
    batch_size = 10

    for i in range(0, len(ids_needing), batch_size):
        batch_ids = ids_needing[i:i + batch_size]
        for lead_id in batch_ids:
            lead = id_to_lead[lead_id]
            insight = generate_insight(lead)
            if insight:
                row = db.query(LeadModel).filter(LeadModel.id == lead_id).first()
                if row:
                    row.ai_insight = insight
                    generated += 1
        db.commit()
        if progress_cb:
            progress_cb(f"AI insights: {min(i + batch_size, len(ids_needing))}/{len(ids_needing)} generated")
        if i + batch_size < len(ids_needing):
            time.sleep(1)

    return generated
