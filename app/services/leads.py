# app/services/leads.py
from db import SessionLocal
from app.db.models import Lead

def save_lead(phone, history):
    session = SessionLocal()
    transcript = "\n".join(
        f"{m['role']}: {m['content']}" for m in history
    )
    session.add(Lead(phone=phone, transcript=transcript))
    session.commit()
    session.close()
