from sqlalchemy import (
    create_engine, Column, Integer, String, Float, Boolean,
    DateTime, ForeignKey, Text, Enum as SAEnum, text
)
from sqlalchemy.orm import declarative_base, sessionmaker, relationship
from datetime import datetime
import enum

DATABASE_URL = "sqlite:///./everest.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class RatingEnum(str, enum.Enum):
    thumbs_up = "thumbs_up"
    thumbs_down = "thumbs_down"


class ReasonEnum(str, enum.Enum):
    too_small = "too_small"
    wrong_submarket = "wrong_submarket"
    wrong_vintage = "wrong_vintage"
    master_meter = "master_meter"
    price_too_high = "price_too_high"
    great_fit = "great_fit"
    strong_value_add = "strong_value_add"
    good_location = "good_location"
    other = "other"


class OutcomeEnum(str, enum.Enum):
    acquired = "acquired"
    passed = "passed"
    in_review = "in_review"


class Lead(Base):
    __tablename__ = "leads"

    id = Column(Integer, primary_key=True, index=True)
    apn = Column(String, unique=True, index=True)
    address = Column(String)
    submarket = Column(String)
    units = Column(Integer)
    year_built = Column(Integer)
    owner_name = Column(String)
    owner_address = Column(String)
    est_value = Column(Float)
    price_per_unit = Column(Float)
    ownership_tenure = Column(Float)
    on_market = Column(Boolean, default=False)
    master_meter_risk = Column(Boolean, default=False)
    fit_score = Column(Float, default=0)
    recommended_action = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)
    # CoStar / on-market fields (nullable — populated via CoStar upload)
    list_price = Column(Float, nullable=True)
    costar_list_date = Column(String, nullable=True)
    days_on_market = Column(Integer, nullable=True)
    price_reduction = Column(Boolean, default=False)
    # Street View (populated during pipeline run)
    street_view_url = Column(String, nullable=True)
    # AI-generated one-sentence deal insight (Priority Outreach leads only)
    ai_insight = Column(Text, nullable=True)

    feedback = relationship("Feedback", back_populates="lead")


class Feedback(Base):
    __tablename__ = "feedback"

    id = Column(Integer, primary_key=True, index=True)
    lead_id = Column(Integer, ForeignKey("leads.id"), nullable=False)
    analyst_name = Column(String)
    rating = Column(SAEnum(RatingEnum), nullable=False)
    reason = Column(SAEnum(ReasonEnum))
    notes = Column(Text)
    outcome = Column(SAEnum(OutcomeEnum), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    lead = relationship("Lead", back_populates="feedback")


class CoStarListing(Base):
    __tablename__ = "costar_listings"

    id = Column(Integer, primary_key=True, index=True)
    address_raw = Column(String, index=True)
    address_normalized = Column(String, index=True)
    list_price = Column(Float, nullable=True)
    list_date = Column(String, nullable=True)
    days_on_market = Column(Integer, nullable=True)
    price_reduction = Column(Boolean, default=False)
    uploaded_at = Column(DateTime, default=datetime.utcnow)


class ScoreWeight(Base):
    __tablename__ = "score_weights"

    id = Column(Integer, primary_key=True, index=True)
    weight_name = Column(String, unique=True)
    value = Column(Float)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class RetrainLog(Base):
    __tablename__ = "retrain_log"

    id = Column(Integer, primary_key=True, index=True)
    accuracy = Column(Float)
    n_samples = Column(Integer)
    blend_mode = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


DEFAULT_WEIGHTS = {
    "units_large": 20.0,
    "units_medium": 10.0,
    "vintage_core": 20.0,
    "vintage_extended": 10.0,
    "tenure_long": 20.0,
    "price_sweet_spot": 20.0,
    "price_acceptable": 10.0,
    "off_market": 15.0,
    "phoenix_msa": 5.0,
    "master_meter_penalty": -15.0,
}


def init_db():
    Base.metadata.create_all(bind=engine)

    # SQLite migration: add new columns to existing `leads` table if missing
    new_lead_cols = {
        "list_price": "REAL",
        "costar_list_date": "TEXT",
        "days_on_market": "INTEGER",
        "price_reduction": "BOOLEAN DEFAULT 0",
        "street_view_url": "TEXT",
        "ai_insight": "TEXT",
    }
    with engine.connect() as conn:
        existing = {row[1] for row in conn.execute(text("PRAGMA table_info(leads)"))}
        for col, col_type in new_lead_cols.items():
            if col not in existing:
                conn.execute(text(f"ALTER TABLE leads ADD COLUMN {col} {col_type}"))
        conn.commit()

    db = SessionLocal()
    try:
        for name, value in DEFAULT_WEIGHTS.items():
            existing = db.query(ScoreWeight).filter(ScoreWeight.weight_name == name).first()
            if not existing:
                db.add(ScoreWeight(weight_name=name, value=value))
        db.commit()
    finally:
        db.close()
