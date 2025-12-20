from app.workers.celery_app import celery
from app.services.conversation_store import save_message, load_conversation, mark_completed
from app.services.leads import save_lead
from app.services.notifications import notify_owner
from app.ai.chat import ask_openai
from app.ai.tts import generate_tts_signed_url
from app.services.usage import record_usage

@celery.task(bind=True, autoretry_for=(Exception,), retry_backoff=5)
def process_ai_message(from_number, business, content, channel="sms"):
    # Save user message
    save_message(from_number, "user", content)

    # Track usage before AI call (optional: could include tokens)
    if channel == "sms":
        record_usage(from_number, business["phone_number"], "sms")

    messages = load_conversation(from_number, business)
    ai_reply = ask_openai(messages, business_id=business.get("id"))

    # Save assistant message
    save_message(from_number, "assistant", ai_reply)

    # Handoff detection
    if business["handoff_message"] in ai_reply:
        mark_completed(from_number)
        history = load_conversation(from_number, business)
        save_lead(from_number, history)
        notify_owner(from_number, history)

    # Voice: generate signed TTS URL
    if channel == "voice":
        signed_url = generate_tts_signed_url(ai_reply)
        return signed_url

    return ai_reply
