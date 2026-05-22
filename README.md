# AI Deal Finder

An AI-powered acquisition pipeline tool for value-add multifamily real estate. Surfaces off-market apartment deals in the Phoenix MSA that match the firm's buy box — and learns from analyst feedback over time using an adaptive ML scoring model.

Built end-to-end as a solo project to replace manual CoStar searches and broker-dependent deal flow with a proprietary, data-driven sourcing pipeline.

---

## What It Does

**The problem:** Most PE firms source deals through brokers, meaning every buyer sees the same listings at the same time. Off-market deals — where the firm can negotiate directly with a motivated seller — require knowing who owns what, how long they've held it, and where to reach them. That information lives in county assessor records, not CoStar.

**The solution:** Pull every qualifying apartment complex directly from county assessor data, score each property against the firm's buy box using a rule-based + ML model, and surface the highest-conviction targets for direct outreach — before they're ever listed.

---

## Key Features

**Deal Sourcing**
- Ingests raw county assessor files (pipe-delimited, 900K+ rows) and joins three datasets on APN to build a complete property picture
- Deduplicates multi-parcel complexes, summing units and values across parcels
- Filters to buy-box criteria: 100+ units, built 1979–2005, Phoenix MSA

**Scoring Engine**
- Rule-based scorer with weighted factors: unit count, vintage, ownership tenure, price/unit, market status, master meter risk
- Adaptive ML layer: LogisticRegression trained on analyst feedback, blends with rule score (60/40 → 40/60 as feedback accumulates)
- Auto-retrains every 10 new feedback entries

**Analyst Workflow**
- Sortable, filterable lead table with street view thumbnails, on-market status, and days on market
- One-click outreach letter generation per lead (owner name + mailing address pre-filled)
- Thumbs up/down feedback with reason tagging (too small, wrong vintage, price too high, etc.)
- Feedback log and model health dashboard

**Data Integrations**
- CoStar CSV upload: cross-references leads against on-market listings, flags status, days on market, price reductions
- Google Street View Static API: property photo cached per lead in SQLite
- Anthropic Claude API: generates one-sentence AI deal insight for Priority Outreach leads

**On-Market Intelligence**
- 3-way market filter: off-market / on-market / all
- On-market staleness scoring: penalizes stale listings, rewards price reductions
- "Move Fast" and "Negotiate Hard" action badges for on-market deals

---

## Tech Stack

| Layer | Stack |
|---|---|
| Frontend | React 18, Vite, Tailwind CSS |
| Backend | FastAPI, Python 3.11 |
| Database | SQLite via SQLAlchemy ORM |
| ML | scikit-learn LogisticRegression |
| AI | Anthropic Claude API (claude-sonnet-4-20250514) |
| Data | Maricopa County assessor files (Apartment Master, Sales Affidavits, Rental Registration) |
| Deployment | Render (backend web service + frontend static site) |

---

## Architecture

```
frontend/          React + Vite + Tailwind
  src/
    components/
      Dashboard.jsx       Main layout, pipeline trigger, CoStar upload
      LeadTable.jsx       Sortable table, street view thumbs, feedback inline
      DetailModal.jsx     Full property detail, score breakdown, Google Maps
      FilterPanel.jsx     Buy box filters, market filter toggle
      FeedbackWidget.jsx  Rating form with reason + outcome tracking
      LetterModal.jsx     Outreach letter generator + download

backend/
  main.py               FastAPI routes, pipeline orchestration
  database.py           SQLAlchemy models + SQLite migrations
  scorer.py             Rule-based scoring logic
  adaptive_scorer.py    ML blend layer, retrain logic
  scraper.py            Pipeline runner, data filtering
  insights.py           Claude API integration, batch insight generation
  photos.py             Google Street View fetch + cache
  outreach.py           Letter template generation
  exporter.py           Excel export (leads + feedback)
  ingest_maricopa.py    County data ingestion (one-time, not for demo)
  seed_demo.py          Demo data seeder (30 synthetic leads)
```

---

## Local Setup

### Prerequisites
- Python 3.11+
- Node.js 18+

### 1. Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
# Optionally add API keys (app works without them)

# Seed demo data (30 synthetic Phoenix MSA leads)
python seed_demo.py

# Start server
uvicorn main:app --reload --port 8000
```

API docs: `http://localhost:8000/docs`

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

App: `http://localhost:5173`

---

## Environment Variables

```env
# backend/.env
RENTCAST_API_KEY=          # optional — RentCast rent comp API
GOOGLE_MAPS_API_KEY=       # optional — enables Street View photos
ANTHROPIC_API_KEY=         # optional — enables AI deal insights
ANALYST_NAMES=Analyst1,Analyst2
```

The app runs fully without any API keys — street view, AI insights, and rent comps degrade gracefully.

---

## Scoring Model

### Rule-Based (always active)

| Signal | Points |
|---|---|
| 150+ units | +20 |
| 100–149 units | +10 |
| Built 1979–1990 | +20 |
| Built 1991–2005 | +10 |
| Ownership tenure 10+ years | +20 |
| Price/unit $110K–$160K | +20 |
| Price/unit $100K–$175K | +10 |
| Off-market | +15 |
| Phoenix MSA | +5 |
| Master meter risk | −15 |

### Adaptive ML Layer

- Activates after 20 analyst ratings
- Features: unit count, vintage, tenure, price/unit, submarket, on-market status, master meter flag
- Blend starts at 60% rule / 40% ML, shifts to 40/60 after 100 ratings
- Auto-retrains every 10 feedback entries; manual retrain available in Model Health

---

## API Reference

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/run-pipeline` | Score and filter leads with buy box params |
| GET | `/api/leads` | Paginated lead list with market filter |
| GET | `/api/leads/{id}` | Single lead detail + score breakdown + feedback history |
| POST | `/api/feedback` | Save analyst rating (triggers retrain at 10-entry intervals) |
| GET | `/api/feedback` | Full feedback log with filtering |
| POST | `/api/retrain` | Manually trigger ML retrain |
| GET | `/api/model-health` | Accuracy trend, rating breakdown, retrain log |
| POST | `/api/generate-letter` | Generate personalized outreach letter |
| POST | `/api/upload-costar` | Upload CoStar CSV to flag on-market leads |
| GET | `/api/export` | Download all leads as Excel |
| GET | `/api/export/feedback` | Download feedback log as Excel |

---

## Deployment

Configured for Render via `render.yaml` (one backend web service + one frontend static site).

```bash
# Backend: uvicorn main:app --host 0.0.0.0 --port $PORT
# Frontend: npm run build → dist/
```
