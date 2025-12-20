# app/services/business_loader.py
import json
from app.db.session import SessionLocal
from app.db.models import Business

def load_business_by_twilio_number(twilio_number: str) -> dict:
    session = SessionLocal()

    business = (
        session.query(Business)
        .filter(Business.phone_number == twilio_number)
        .first()
    )

    session.close()

    if not business:
        raise Exception(f"No business configured for {twilio_number}")

    return {
        "id": business.id,
        "name": business.name,
        "type": business.type,
        "questions": json.loads(business.questions),
        "handoff_message": business.handoff_message,
        "ai_sms_enabled": business.ai_sms_enabled,
        "ai_call_enabled": business.ai_call_enabled,
    }
