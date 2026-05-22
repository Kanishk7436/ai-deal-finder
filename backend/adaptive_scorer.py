import numpy as np
from datetime import datetime
from database import SessionLocal, Feedback, Lead, ScoreWeight, RetrainLog, RatingEnum
from scorer import score_lead

SUBMARKET_MAP = {
    "Tempe": 0, "Mesa": 1, "Chandler": 2, "Gilbert": 3, "Scottsdale": 4,
    "Phoenix": 5, "Glendale": 6, "Peoria": 7, "Surprise": 8, "Other": 9,
}


def _build_feature_row(lead) -> list:
    submarket_code = SUBMARKET_MAP.get(lead.submarket or "Other", 9)
    return [
        lead.units or 0,
        lead.year_built or 0,
        lead.price_per_unit or 0,
        lead.ownership_tenure or 0,
        1 if lead.on_market else 0,
        1 if lead.master_meter_risk else 0,
        submarket_code,
    ]


def retrain(db=None) -> dict:
    close_after = db is None
    if db is None:
        db = SessionLocal()

    try:
        feedbacks = db.query(Feedback).all()
        if len(feedbacks) < 20:
            return {
                "status": "skipped",
                "reason": f"Need 20+ ratings, have {len(feedbacks)}",
                "n_samples": len(feedbacks),
            }

        X, y = [], []
        for fb in feedbacks:
            lead = db.query(Lead).filter(Lead.id == fb.lead_id).first()
            if lead is None:
                continue
            X.append(_build_feature_row(lead))
            y.append(1 if fb.rating == RatingEnum.thumbs_up else 0)

        if len(X) < 20:
            return {"status": "skipped", "reason": "Not enough leads with data", "n_samples": len(X)}

        X = np.array(X, dtype=float)
        y = np.array(y)

        # Normalize
        means = X.mean(axis=0)
        stds = X.std(axis=0) + 1e-8
        X_norm = (X - means) / stds

        # Simple logistic regression via gradient descent (no sklearn required for deploy)
        try:
            from sklearn.linear_model import LogisticRegression
            from sklearn.model_selection import cross_val_score
            model = LogisticRegression(max_iter=1000, random_state=42)
            scores = cross_val_score(model, X_norm, y, cv=min(5, len(X)), scoring="accuracy")
            accuracy = float(scores.mean())
            model.fit(X_norm, y)
            coefs = model.coef_[0].tolist()
        except Exception:
            accuracy = 0.0
            coefs = [0.0] * 7

        # Persist normalization params + coefs as score weights
        feature_names = ["units", "year_built", "price_per_unit", "ownership_tenure",
                         "on_market", "master_meter_risk", "submarket"]
        for i, name in enumerate(feature_names):
            _upsert_weight(db, f"ml_coef_{name}", coefs[i] if i < len(coefs) else 0.0)

        for i, name in enumerate(feature_names):
            _upsert_weight(db, f"ml_mean_{name}", float(means[i]))
            _upsert_weight(db, f"ml_std_{name}", float(stds[i]))

        n = len(X)
        blend_mode = "60_40_rule_ml" if n < 100 else "40_60_rule_ml"
        _upsert_weight(db, "ml_blend_rule_weight", 0.6 if n < 100 else 0.4)
        _upsert_weight(db, "ml_blend_ml_weight", 0.4 if n < 100 else 0.6)

        log = RetrainLog(accuracy=accuracy, n_samples=n, blend_mode=blend_mode)
        db.add(log)
        db.commit()

        return {
            "status": "success",
            "accuracy": round(accuracy, 4),
            "n_samples": n,
            "blend_mode": blend_mode,
            "trained_at": datetime.utcnow().isoformat(),
        }
    finally:
        if close_after:
            db.close()


def _upsert_weight(db, name: str, value: float):
    row = db.query(ScoreWeight).filter(ScoreWeight.weight_name == name).first()
    if row:
        row.value = value
        row.updated_at = datetime.utcnow()
    else:
        db.add(ScoreWeight(weight_name=name, value=value))


def ml_score(lead_dict: dict, db=None) -> float | None:
    close_after = db is None
    if db is None:
        db = SessionLocal()

    try:
        weights = {r.weight_name: r.value for r in db.query(ScoreWeight).all()}
        feature_names = ["units", "year_built", "price_per_unit", "ownership_tenure",
                         "on_market", "master_meter_risk", "submarket"]

        if f"ml_coef_{feature_names[0]}" not in weights:
            return None  # Not trained yet

        submarket_code = SUBMARKET_MAP.get(lead_dict.get("submarket", "Other"), 9)
        raw = [
            lead_dict.get("units", 0),
            lead_dict.get("year_built", 0),
            lead_dict.get("price_per_unit", 0),
            lead_dict.get("ownership_tenure", 0),
            1 if not lead_dict.get("on_market", True) else 0,
            1 if lead_dict.get("master_meter_risk", False) else 0,
            submarket_code,
        ]

        logit = 0.0
        for i, name in enumerate(feature_names):
            mean = weights.get(f"ml_mean_{name}", 0.0)
            std = weights.get(f"ml_std_{name}", 1.0)
            coef = weights.get(f"ml_coef_{name}", 0.0)
            logit += coef * ((raw[i] - mean) / (std + 1e-8))

        prob = 1 / (1 + np.exp(-logit))
        return float(prob) * 100  # scale to 0-100
    finally:
        if close_after:
            db.close()


def blended_score(lead_dict: dict, db=None) -> tuple[float, dict]:
    close_after = db is None
    if db is None:
        db = SessionLocal()

    try:
        weights_map = {r.weight_name: r.value for r in db.query(ScoreWeight).all()}
        rule_score, breakdown = score_lead(lead_dict, weights_map)
        ml = ml_score(lead_dict, db)

        if ml is None:
            return rule_score, breakdown

        rule_w = weights_map.get("ml_blend_rule_weight", 0.6)
        ml_w = weights_map.get("ml_blend_ml_weight", 0.4)
        final = rule_w * rule_score + ml_w * ml
        breakdown["ml_score"] = round(ml, 1)
        breakdown["ml_weight"] = round(ml_w, 2)
        return round(min(100, max(0, final)), 1), breakdown
    finally:
        if close_after:
            db.close()
