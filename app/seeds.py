# app/seeds.py
import argparse
from .db import Base, engine, SessionLocal
from .models import Submission, Card, StatusEvent

def init_db():
    Base.metadata.create_all(bind=engine)
    print("DB initialized.")

def seed_demo():
    db = SessionLocal()
    # upsert by tracking_id
    sub = db.query(Submission).filter(Submission.tracking_id == "WL-240001").first()
    if not sub:
        sub = Submission(tracking_id="WL-240001", psa_order_no="1234567", customer_name="Alice", notes="Demo submission")
        db.add(sub)
        db.commit()
        db.refresh(sub)

    if not db.query(Card).filter(Card.submission_id == sub.id).first():
        db.add(Card(submission_id=sub.id, title="2025 POKEMON KOREAN SV-P PROMO 173 DITTO ..."))
        db.commit()

    existing = {e.phase for e in db.query(StatusEvent).filter(StatusEvent.submission_id == sub.id).all()}
    for p in ['received','order_preparing','docs_review','grading','encapsulation','qc']:
        if p not in existing:
            db.add(StatusEvent(submission_id=sub.id, phase=p, detail=f"seed: {p}"))
    db.commit()
    db.close()
    print("Seeded demo data.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--init", action="store_true")
    parser.add_argument("--seed", action="store_true")
    args = parser.parse_args()

    if args.init: init_db()
    if args.seed: seed_demo()