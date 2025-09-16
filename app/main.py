# app/main.py
import os
from fastapi import FastAPI, Depends, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
from dotenv import load_dotenv
from sqlalchemy.orm import Session
from .db import Base, engine, get_db
from .models import Submission, Card, StatusEvent

load_dotenv()

ADMIN_TOKEN = os.getenv("ADMIN_TOKEN", "change-me")
ALLOW_ORIGINS = os.getenv("ALLOW_ORIGINS", "*")

app = FastAPI(title="PSA Status Tracker (Python Minimal)")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if ALLOW_ORIGINS == "*" else [o.strip() for o in ALLOW_ORIGINS.split(",")],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 建表（簡易版）
Base.metadata.create_all(bind=engine)

PHASE_ORDER = ['received','order_preparing','docs_review','grading','encapsulation','qc','complete','shipped']

class CardUpdate(BaseModel):
    id: Optional[int] = None
    cert_no: Optional[str] = None
    grade: Optional[str] = None

class AdminUpdateBody(BaseModel):
    trackingId: str
    phase: str
    detail: Optional[str] = None
    cardUpdates: Optional[List[CardUpdate]] = None

class BulkRow(BaseModel):
    trackingId: str
    phase: str
    detail: Optional[str] = None

class BulkBody(BaseModel):
    rows: List[BulkRow]

def require_admin(auth_header: Optional[str] = Header(default=None, alias="Authorization")):
    token = (auth_header or "").replace("Bearer ", "").strip()
    if token != ADMIN_TOKEN:
        raise HTTPException(status_code=401, detail="Unauthorized")
    return True

@app.get("/api/status/{tracking_id}")
def get_status(tracking_id: str, db: Session = Depends(get_db)):
    sub = db.query(Submission).filter(Submission.tracking_id == tracking_id).first()
    if not sub:
        raise HTTPException(status_code=404, detail="Not found")

    events = db.query(StatusEvent).filter(StatusEvent.submission_id == sub.id).order_by(StatusEvent.created_at.asc()).all()
    cards = db.query(Card).filter(Card.submission_id == sub.id).all()

    steps = []
    for ph in PHASE_ORDER:
        first = next((e for e in events if e.phase == ph), None)
        steps.append({
            "phase": ph,
            "done": first is not None,
            "firstDoneAt": first.created_at.isoformat() if first else None
        })

    return {
        "trackingId": sub.tracking_id,
        "psaOrderNo": sub.psa_order_no,
        "steps": steps,
        "cards": [{"id": c.id, "title": c.title, "cert_no": c.cert_no, "grade": c.grade} for c in cards]
    }

@app.post("/api/admin/update")
def admin_update(body: AdminUpdateBody, db: Session = Depends(get_db), _: bool = Depends(require_admin)):
    sub = db.query(Submission).filter(Submission.tracking_id == body.trackingId).first()
    if not sub:
        raise HTTPException(status_code=404, detail="Submission not found")

    ev = StatusEvent(submission_id=sub.id, phase=body.phase, detail=body.detail or None)
    db.add(ev)

    if body.cardUpdates:
        for cu in body.cardUpdates:
            if not cu.id: 
                continue
            card = db.query(Card).filter(Card.id == cu.id, Card.submission_id == sub.id).first()
            if not card:
                continue
            if cu.cert_no is not None: card.cert_no = cu.cert_no
            if cu.grade is not None: card.grade = cu.grade

    db.commit()
    return {"ok": True}

@app.post("/api/admin/bulk")
def admin_bulk(body: BulkBody, db: Session = Depends(get_db), _: bool = Depends(require_admin)):
    count = 0
    for row in body.rows:
        sub = db.query(Submission).filter(Submission.tracking_id == row.trackingId).first()
        if not sub:
            continue
        db.add(StatusEvent(submission_id=sub.id, phase=row.phase, detail=row.detail or None))
        count += 1
    db.commit()
    return {"ok": True, "count": count}


from fastapi.staticfiles import StaticFiles
import os, pathlib
STATIC_DIR = pathlib.Path(__file__).resolve().parent.parent / "client"
app.mount("/", StaticFiles(directory=str(STATIC_DIR), html=True), name="client")