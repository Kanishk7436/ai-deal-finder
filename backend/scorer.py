from database import ScoreWeight, SessionLocal


def get_weights():
    db = SessionLocal()
    try:
        rows = db.query(ScoreWeight).all()
        return {r.weight_name: r.value for r in rows}
    finally:
        db.close()


def score_lead(lead: dict, weights: dict = None) -> tuple[float, dict]:
    if weights is None:
        weights = get_weights()

    breakdown = {}
    score = 0.0

    units = lead.get("units", 0)
    if units >= 150:
        pts = weights.get("units_large", 20)
        score += pts
        breakdown["units_large"] = pts
    elif units >= 100:
        pts = weights.get("units_medium", 10)
        score += pts
        breakdown["units_medium"] = pts

    year = lead.get("year_built", 0)
    if 1979 <= year <= 1990:
        pts = weights.get("vintage_core", 20)
        score += pts
        breakdown["vintage_core"] = pts
    elif 1991 <= year <= 2005:
        pts = weights.get("vintage_extended", 10)
        score += pts
        breakdown["vintage_extended"] = pts

    tenure = lead.get("ownership_tenure") or 0
    if tenure >= 10:
        pts = weights.get("tenure_long", 20)
        score += pts
        breakdown["tenure_long"] = pts

    ppu = lead.get("price_per_unit") or 0
    if 110_000 <= ppu <= 160_000:
        pts = weights.get("price_sweet_spot", 20)
        score += pts
        breakdown["price_sweet_spot"] = pts
    elif 100_000 <= ppu <= 175_000:
        pts = weights.get("price_acceptable", 10)
        score += pts
        breakdown["price_acceptable"] = pts

    if not lead.get("on_market", True):
        pts = weights.get("off_market", 15)
        score += pts
        breakdown["off_market"] = pts
    else:
        # On-market staleness adjustment
        dom = lead.get("days_on_market") or 0
        if dom < 90:
            pts = -15
        elif dom < 180:
            pts = -5
        else:
            pts = 0  # 180+ days = highly motivated seller, no penalty
        if pts != 0:
            score += pts
            breakdown["on_market_staleness"] = pts
        if lead.get("price_reduction", False):
            score += 5
            breakdown["price_reduction_bonus"] = 5

    if lead.get("submarket"):
        pts = weights.get("phoenix_msa", 5)
        score += pts
        breakdown["phoenix_msa"] = pts

    if lead.get("master_meter_risk", False):
        pts = weights.get("master_meter_penalty", -15)
        score += pts
        breakdown["master_meter_penalty"] = pts

    score = max(0.0, min(100.0, score))
    return round(score, 1), breakdown


def recommend_action(score: float, on_market: bool = False, days_on_market: int = 0) -> str:
    if on_market:
        dom = days_on_market or 0
        if score >= 70:
            return "Move Fast"
        elif dom >= 90:
            return "Negotiate Hard"
        elif score >= 50:
            return "Monitor"
        elif score >= 30:
            return "Low Priority"
        return "Pass"
    # Off-market logic unchanged
    if score >= 70:
        return "Priority Outreach"
    elif score >= 50:
        return "Monitor"
    elif score >= 30:
        return "Low Priority"
    return "Pass"
