import os
import asyncio
import json
from datetime import datetime
from typing import Optional, List
from fastapi import FastAPI, Depends, HTTPException, BackgroundTasks, UploadFile, File, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, Response
from pydantic import BaseModel
from sqlalchemy.orm import Session
import tempfile

from database import (
    get_db, init_db, Lead, Feedback, ScoreWeight, RetrainLog,
    CoStarListing, RatingEnum, ReasonEnum, OutcomeEnum, SessionLocal,
)
from scorer import score_lead, recommend_action
from adaptive_scorer import retrain, blended_score
from outreach import generate_letter
from exporter import export_leads_excel, export_feedback_excel

app = FastAPI(title="AI Deal Finder API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory pipeline state
_pipeline_status = {"running": False, "messages": [], "last_run": None}
_last_leads: list[dict] = []


@app.on_event("startup")
def startup():
    init_db()


# ─── Pipeline ────────────────────────────────────────────────────────────────

class PipelineFilters(BaseModel):
    min_units: int = 100
    max_units: int = 9999
    min_year: int = 1979
    max_year: int = 2005
    min_ppu: float = 100_000
    max_ppu: float = 175_000
    submarkets: List[str] = []
    market_filter: str = "off_market"   # "off_market" | "on_market" | "all"
    min_score: float = 0


@app.post("/api/run-pipeline")
async def run_pipeline_endpoint(filters: PipelineFilters, db: Session = Depends(get_db)):
    global _pipeline_status, _last_leads

    if _pipeline_status["running"]:
        raise HTTPException(status_code=409, detail="Pipeline already running")

    _pipeline_status = {"running": True, "messages": [], "last_run": None}
    _last_leads = []

    def progress_cb(msg: str):
        _pipeline_status["messages"].append({"text": msg, "ts": datetime.utcnow().isoformat()})

    try:
        from scraper import run_pipeline
        leads = run_pipeline(filters.dict(), progress_cb=progress_cb)

        # Persist to SQLite (upsert by APN)
        saved_leads = []
        upsert_fields = [
            "address", "submarket", "units", "year_built", "owner_name",
            "owner_address", "est_value", "price_per_unit", "ownership_tenure",
            "on_market", "master_meter_risk", "fit_score", "recommended_action",
            "list_price", "costar_list_date", "days_on_market", "price_reduction",
        ]
        for lead in leads:
            apn = lead.get("apn", "")
            existing = db.query(Lead).filter(Lead.apn == apn).first()
            if existing:
                for field in upsert_fields:
                    if field in lead:
                        setattr(existing, field, lead[field])
                # Preserve cached street_view_url — only overwrite if lead provides one
                if lead.get("street_view_url") is not None:
                    existing.street_view_url = lead["street_view_url"]
                db_lead = existing
            else:
                db_lead = Lead(
                    apn=apn,
                    address=lead.get("address"),
                    submarket=lead.get("submarket"),
                    units=lead.get("units"),
                    year_built=lead.get("year_built"),
                    owner_name=lead.get("owner_name"),
                    owner_address=lead.get("owner_address"),
                    est_value=lead.get("est_value"),
                    price_per_unit=lead.get("price_per_unit"),
                    ownership_tenure=lead.get("ownership_tenure"),
                    on_market=lead.get("on_market", False),
                    master_meter_risk=lead.get("master_meter_risk", False),
                    fit_score=lead.get("fit_score", 0),
                    recommended_action=lead.get("recommended_action"),
                    list_price=lead.get("list_price"),
                    costar_list_date=lead.get("costar_list_date"),
                    days_on_market=lead.get("days_on_market"),
                    price_reduction=lead.get("price_reduction", False),
                )
                db.add(db_lead)

            db.flush()
            lead_data = _lead_to_dict(db_lead)
            lead_data["score_breakdown"] = lead.get("score_breakdown", {})
            saved_leads.append(lead_data)

        db.commit()

        # Fetch Street View URLs for leads that don't have one yet (cached in DB)
        from photos import fetch_street_view_urls
        fetch_street_view_urls(saved_leads, db, progress_cb=progress_cb)
        db.commit()

        _last_leads = saved_leads
        _pipeline_status["running"] = False
        _pipeline_status["last_run"] = datetime.utcnow().isoformat()

        return {
            "status": "complete",
            "count": len(saved_leads),
            "leads": saved_leads,
            "messages": _pipeline_status["messages"],
            "last_run": _pipeline_status["last_run"],
        }
    except Exception as e:
        _pipeline_status["running"] = False
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/pipeline-status")
def pipeline_status():
    return _pipeline_status


# SSE endpoint for real-time pipeline progress
@app.get("/api/pipeline-stream")
async def pipeline_stream():
    async def event_generator():
        last_idx = 0
        while _pipeline_status["running"] or last_idx < len(_pipeline_status["messages"]):
            msgs = _pipeline_status["messages"]
            while last_idx < len(msgs):
                msg = msgs[last_idx]
                yield f"data: {json.dumps(msg)}\n\n"
                last_idx += 1
            if not _pipeline_status["running"]:
                yield f"data: {json.dumps({'text': '__done__'})}\n\n"
                break
            await asyncio.sleep(0.3)

    return StreamingResponse(event_generator(), media_type="text/event-stream")


# ─── Leads ────────────────────────────────────────────────────────────────────

@app.get("/api/leads")
def get_leads(
    skip: int = 0,
    limit: int = 100,
    min_score: float = 0,
    submarket: Optional[str] = None,
    market_filter: Optional[str] = None,
    db: Session = Depends(get_db),
):
    q = db.query(Lead).filter(Lead.fit_score >= min_score)
    if submarket:
        q = q.filter(Lead.submarket == submarket)
    if market_filter == "off_market":
        q = q.filter(Lead.on_market == False)
    elif market_filter == "on_market":
        q = q.filter(Lead.on_market == True)
    q = q.order_by(Lead.fit_score.desc())
    total = q.count()
    leads = q.offset(skip).limit(limit).all()
    return {
        "total": total,
        "leads": [_lead_to_dict(l) for l in leads],
    }


@app.get("/api/leads/{lead_id}")
def get_lead(lead_id: int, db: Session = Depends(get_db)):
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    data = _lead_to_dict(lead)
    _, breakdown = blended_score(_lead_to_dict(lead), db)
    data["score_breakdown"] = breakdown
    data["feedback_history"] = [_fb_to_dict(fb) for fb in lead.feedback]
    return data


# ─── Feedback ─────────────────────────────────────────────────────────────────

class FeedbackIn(BaseModel):
    lead_id: int
    analyst_name: str
    rating: str
    reason: Optional[str] = None
    notes: Optional[str] = None
    outcome: Optional[str] = None


@app.post("/api/feedback")
def post_feedback(body: FeedbackIn, db: Session = Depends(get_db)):
    lead = db.query(Lead).filter(Lead.id == body.lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    try:
        rating_val = RatingEnum(body.rating)
    except ValueError:
        raise HTTPException(status_code=422, detail=f"Invalid rating: {body.rating}")

    reason_val = None
    if body.reason:
        try:
            reason_val = ReasonEnum(body.reason)
        except ValueError:
            raise HTTPException(status_code=422, detail=f"Invalid reason: {body.reason}")

    outcome_val = None
    if body.outcome:
        try:
            outcome_val = OutcomeEnum(body.outcome)
        except ValueError:
            raise HTTPException(status_code=422, detail=f"Invalid outcome: {body.outcome}")

    fb = Feedback(
        lead_id=body.lead_id,
        analyst_name=body.analyst_name,
        rating=rating_val,
        reason=reason_val,
        notes=body.notes,
        outcome=outcome_val,
    )
    db.add(fb)
    db.commit()
    db.refresh(fb)

    # Auto-retrain after every 10 new entries
    total_feedback = db.query(Feedback).count()
    if total_feedback > 0 and total_feedback % 10 == 0:
        try:
            retrain(db)
        except Exception:
            pass

    return _fb_to_dict(fb)


@app.get("/api/feedback")
def get_feedback(
    skip: int = 0,
    limit: int = 200,
    rating: Optional[str] = None,
    reason: Optional[str] = None,
    outcome: Optional[str] = None,
    db: Session = Depends(get_db),
):
    q = db.query(Feedback, Lead).join(Lead, Feedback.lead_id == Lead.id)

    if rating:
        try:
            q = q.filter(Feedback.rating == RatingEnum(rating))
        except ValueError:
            pass
    if reason:
        try:
            q = q.filter(Feedback.reason == ReasonEnum(reason))
        except ValueError:
            pass
    if outcome:
        try:
            q = q.filter(Feedback.outcome == OutcomeEnum(outcome))
        except ValueError:
            pass

    total = q.count()
    rows = q.order_by(Feedback.created_at.desc()).offset(skip).limit(limit).all()

    result = []
    for fb, lead in rows:
        d = _fb_to_dict(fb)
        d["address"] = lead.address
        d["submarket"] = lead.submarket
        d["fit_score"] = lead.fit_score
        result.append(d)

    return {"total": total, "feedback": result}


# ─── Model ────────────────────────────────────────────────────────────────────

@app.post("/api/retrain")
def trigger_retrain(db: Session = Depends(get_db)):
    result = retrain(db)
    return result


@app.get("/api/model-health")
def model_health(db: Session = Depends(get_db)):
    total = db.query(Feedback).count()
    ups = db.query(Feedback).filter(Feedback.rating == RatingEnum.thumbs_up).count()
    downs = db.query(Feedback).filter(Feedback.rating == RatingEnum.thumbs_down).count()

    # Reason breakdown
    from sqlalchemy import func
    pass_reasons = (
        db.query(Feedback.reason, func.count(Feedback.id).label("cnt"))
        .filter(Feedback.rating == RatingEnum.thumbs_down)
        .filter(Feedback.reason != None)
        .group_by(Feedback.reason)
        .order_by(func.count(Feedback.id).desc())
        .all()
    )
    approve_reasons = (
        db.query(Feedback.reason, func.count(Feedback.id).label("cnt"))
        .filter(Feedback.rating == RatingEnum.thumbs_up)
        .filter(Feedback.reason != None)
        .group_by(Feedback.reason)
        .order_by(func.count(Feedback.id).desc())
        .all()
    )

    retrain_logs = (
        db.query(RetrainLog)
        .order_by(RetrainLog.created_at.desc())
        .limit(20)
        .all()
    )

    last_retrain = None
    last_accuracy = None
    if retrain_logs:
        last_retrain = retrain_logs[0].created_at.isoformat()
        last_accuracy = retrain_logs[0].accuracy

    accuracy_trend = [
        {"date": r.created_at.isoformat(), "accuracy": r.accuracy, "n": r.n_samples}
        for r in reversed(retrain_logs)
    ]

    return {
        "total_ratings": total,
        "thumbs_up": ups,
        "thumbs_down": downs,
        "pct_up": round(ups / total * 100, 1) if total else 0,
        "pct_down": round(downs / total * 100, 1) if total else 0,
        "pass_reasons": [{"reason": str(r.reason), "count": r.cnt} for r in pass_reasons],
        "approve_reasons": [{"reason": str(r.reason), "count": r.cnt} for r in approve_reasons],
        "last_retrained": last_retrain,
        "last_accuracy": last_accuracy,
        "accuracy_trend": accuracy_trend,
        "model_ready": total >= 20,
    }


# ─── Outreach ─────────────────────────────────────────────────────────────────

class LetterRequest(BaseModel):
    lead_id: int


@app.post("/api/generate-letter")
def generate_letter_endpoint(body: LetterRequest, db: Session = Depends(get_db)):
    lead = db.query(Lead).filter(Lead.id == body.lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    letter = generate_letter(_lead_to_dict(lead))
    return {"letter": letter, "address": lead.address, "owner": lead.owner_name}


# ─── Export ───────────────────────────────────────────────────────────────────

@app.get("/api/export")
def export_leads(db: Session = Depends(get_db)):
    leads = db.query(Lead).order_by(Lead.fit_score.desc()).all()
    data = export_leads_excel([_lead_to_dict(l) for l in leads])
    return Response(
        content=data,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=ai_deal_finder_leads.xlsx"},
    )


@app.get("/api/export/feedback")
def export_feedback(db: Session = Depends(get_db)):
    rows = db.query(Feedback, Lead).join(Lead, Feedback.lead_id == Lead.id).all()
    data_list = []
    for fb, lead in rows:
        d = _fb_to_dict(fb)
        d["address"] = lead.address
        d["submarket"] = lead.submarket
        d["fit_score"] = lead.fit_score
        data_list.append(d)
    data = export_feedback_excel(data_list)
    return Response(
        content=data,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=ai_deal_finder_feedback.xlsx"},
    )


# ─── Upload CSV ───────────────────────────────────────────────────────────────

@app.post("/api/upload-csv")
async def upload_csv(file: UploadFile = File(...)):
    if not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files accepted")
    with tempfile.NamedTemporaryFile(suffix=".csv", delete=False) as tmp:
        tmp.write(await file.read())
        return {"path": tmp.name, "filename": file.filename}


# ─── CoStar Upload ────────────────────────────────────────────────────────────

@app.post("/api/upload-costar")
async def upload_costar(file: UploadFile = File(...), db: Session = Depends(get_db)):
    if not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files accepted")

    import pandas as pd
    from scraper import _normalize_address

    content = await file.read()
    try:
        import io
        df = pd.read_csv(io.BytesIO(content), low_memory=False)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Could not parse CSV: {e}")

    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]

    # Flexible column mapping for common CoStar export formats
    addr_cols = ["property_address", "address", "property_name", "building_address"]
    price_cols = ["asking_price", "list_price", "price", "sale_price"]
    date_cols = ["list_date", "date_listed", "listing_date", "on_market_date"]
    dom_cols = ["days_on_market", "dom", "days_listed"]
    reduction_cols = ["price_reduction", "price_reduced", "reduced"]

    def find_col(candidates):
        for c in candidates:
            if c in df.columns:
                return c
        return None

    addr_col = find_col(addr_cols)
    if not addr_col:
        raise HTTPException(status_code=400, detail="No address column found in CoStar CSV. Expected one of: " + ", ".join(addr_cols))

    price_col = find_col(price_cols)
    date_col = find_col(date_cols)
    dom_col = find_col(dom_cols)
    reduction_col = find_col(reduction_cols)

    from datetime import date as date_type

    # Parse and store CoStar listings
    costar_rows = []
    for _, row in df.iterrows():
        raw_addr = str(row.get(addr_col, "") or "").strip()
        if not raw_addr or raw_addr.lower() == "nan":
            continue

        list_price = None
        if price_col:
            try:
                list_price = float(str(row[price_col]).replace("$", "").replace(",", ""))
            except (ValueError, TypeError):
                pass

        list_date_str = None
        dom_val = None
        if date_col:
            try:
                import pandas as pd2
                parsed = pd2.to_datetime(row[date_col], errors="coerce")
                if not pd2.isna(parsed):
                    list_date_str = parsed.date().isoformat()
                    dom_val = (date_type.today() - parsed.date()).days
            except Exception:
                pass
        if dom_col and dom_val is None:
            try:
                dom_val = int(float(str(row[dom_col]).replace(",", "")))
            except (ValueError, TypeError):
                pass

        price_reduced = False
        if reduction_col:
            try:
                val = str(row[reduction_col]).lower().strip()
                price_reduced = val in ("yes", "true", "1", "y", "reduced")
            except Exception:
                pass

        normalized = _normalize_address(raw_addr)
        costar_rows.append({
            "address_raw": raw_addr,
            "address_normalized": normalized,
            "list_price": list_price,
            "list_date": list_date_str,
            "days_on_market": dom_val,
            "price_reduction": price_reduced,
        })
        # Upsert into costar_listings
        existing_cs = db.query(CoStarListing).filter(
            CoStarListing.address_normalized == normalized
        ).first()
        if existing_cs:
            existing_cs.list_price = list_price
            existing_cs.list_date = list_date_str
            existing_cs.days_on_market = dom_val
            existing_cs.price_reduction = price_reduced
            existing_cs.address_raw = raw_addr
        else:
            db.add(CoStarListing(
                address_raw=raw_addr,
                address_normalized=normalized,
                list_price=list_price,
                list_date=list_date_str,
                days_on_market=dom_val,
                price_reduction=price_reduced,
            ))

    db.commit()

    # Cross-reference against all leads in DB
    costar_normalized = {r["address_normalized"]: r for r in costar_rows}
    all_leads = db.query(Lead).all()
    matched = 0
    unmatched = 0

    for lead in all_leads:
        lead_norm = _normalize_address(lead.address or "")
        cs = costar_normalized.get(lead_norm)
        if cs:
            lead.on_market = True
            lead.list_price = cs["list_price"]
            lead.costar_list_date = cs["list_date"]
            lead.days_on_market = cs["days_on_market"]
            lead.price_reduction = cs["price_reduction"]
            matched += 1
        else:
            lead.on_market = False
            unmatched += 1

    db.commit()

    return {
        "status": "ok",
        "costar_listings": len(costar_rows),
        "leads_matched_on_market": matched,
        "leads_marked_off_market": unmatched,
    }


# ─── AI Features ──────────────────────────────────────────────────────────────

class ChatRequest(BaseModel):
    lead_id: int
    message: str


@app.post("/api/leads/chat")
def lead_chat(body: ChatRequest, db: Session = Depends(get_db)):
    import os
    from dotenv import load_dotenv
    load_dotenv()
    api_key = os.getenv("ANTHROPIC_API_KEY", "")
    if not api_key:
        raise HTTPException(status_code=503, detail="ANTHROPIC_API_KEY not configured")

    lead = db.query(Lead).filter(Lead.id == body.lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    import anthropic
    client = anthropic.Anthropic(api_key=api_key)

    lead_dict = _lead_to_dict(lead)
    context = (
        f"Property: {lead_dict['address']}\n"
        f"Units: {lead_dict['units']} | Year Built: {lead_dict['year_built']} | Submarket: {lead_dict['submarket']}\n"
        f"Est. Value: ${lead_dict['est_value']:,.0f} | Price/Unit: ${lead_dict['price_per_unit']:,.0f}\n"
        f"Ownership Tenure: {lead_dict['ownership_tenure']} years\n"
        f"Owner: {lead_dict['owner_name']} — {lead_dict['owner_address']}\n"
        f"On Market: {lead_dict['on_market']} | Master Meter Risk: {lead_dict['master_meter_risk']}\n"
        f"Fit Score: {lead_dict['fit_score']} | Recommended Action: {lead_dict['recommended_action']}\n"
        f"AI Insight: {lead_dict.get('ai_insight') or 'Not yet generated'}"
    )

    msg = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=300,
        system=(
            "You are an AI acquisitions analyst for a value-add multifamily PE firm targeting "
            "Phoenix MSA properties (100+ units, built 1979-2005). You have full data on a specific "
            "property. Answer the analyst's question concisely and directly using the property data. "
            "Be specific — reference actual numbers. Max 3 sentences."
        ),
        messages=[
            {"role": "user", "content": f"Property data:\n{context}\n\nQuestion: {body.message}"}
        ],
    )
    return {"reply": msg.content[0].text.strip()}


class MarketPulseRequest(BaseModel):
    total_leads: int
    priority_count: int
    monitor_count: int
    avg_score: float
    submarkets: dict
    avg_tenure: Optional[float] = None
    long_hold_count: int = 0
    filters: dict = {}


@app.post("/api/market-pulse")
def market_pulse(body: MarketPulseRequest, db: Session = Depends(get_db)):
    import os
    from dotenv import load_dotenv
    load_dotenv()
    api_key = os.getenv("ANTHROPIC_API_KEY", "")
    if not api_key:
        raise HTTPException(status_code=503, detail="ANTHROPIC_API_KEY not configured")

    import anthropic
    client = anthropic.Anthropic(api_key=api_key)

    submarket_str = ", ".join(f"{k} ({v} leads)" for k, v in sorted(body.submarkets.items(), key=lambda x: -x[1])[:5])

    prompt = (
        f"Current pipeline snapshot:\n"
        f"- Total leads in view: {body.total_leads}\n"
        f"- Priority Outreach (score 70+): {body.priority_count}\n"
        f"- Monitor (score 50-69): {body.monitor_count}\n"
        f"- Average fit score: {body.avg_score:.1f}\n"
        f"- Long-hold owners (10+ years): {body.long_hold_count}\n"
        f"- Avg ownership tenure: {body.avg_tenure:.1f} years\n"
        f"- Top submarkets: {submarket_str}\n"
        f"- Active filters: {body.filters}\n\n"
        "Write a 2-3 sentence market pulse summary for a PE acquisitions team. "
        "Highlight the most actionable insight — which submarket to focus on, what the tenure data signals, "
        "and what to do this week. Be direct and specific. No generic filler."
    )

    msg = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=200,
        system=(
            "You are an AI deal sourcing analyst. Give sharp, data-driven pipeline summaries "
            "to a PE acquisitions team. Reference specific numbers. No fluff."
        ),
        messages=[{"role": "user", "content": prompt}],
    )
    return {"pulse": msg.content[0].text.strip()}


# ─── Helpers ──────────────────────────────────────────────────────────────────

def _lead_to_dict(lead: Lead) -> dict:
    return {
        "id": lead.id,
        "apn": lead.apn,
        "address": lead.address,
        "submarket": lead.submarket,
        "units": lead.units,
        "year_built": lead.year_built,
        "owner_name": lead.owner_name,
        "owner_address": lead.owner_address,
        "est_value": lead.est_value,
        "price_per_unit": lead.price_per_unit,
        "ownership_tenure": lead.ownership_tenure,
        "on_market": lead.on_market,
        "master_meter_risk": lead.master_meter_risk,
        "fit_score": lead.fit_score,
        "recommended_action": lead.recommended_action,
        "created_at": lead.created_at.isoformat() if lead.created_at else None,
        # CoStar / on-market fields
        "list_price": lead.list_price,
        "costar_list_date": lead.costar_list_date,
        "days_on_market": lead.days_on_market,
        "price_reduction": lead.price_reduction,
        # Street View
        "street_view_url": lead.street_view_url,
        # AI insight
        "ai_insight": lead.ai_insight,
    }


def _fb_to_dict(fb: Feedback) -> dict:
    return {
        "id": fb.id,
        "lead_id": fb.lead_id,
        "analyst_name": fb.analyst_name,
        "rating": fb.rating.value if fb.rating else None,
        "reason": fb.reason.value if fb.reason else None,
        "notes": fb.notes,
        "outcome": fb.outcome.value if fb.outcome else None,
        "created_at": fb.created_at.isoformat() if fb.created_at else None,
    }
