from app.workers.celery_app import celery
from app.services.conversation_store import load_voice_history, save_voice_message, mark_completed
from app.services.notifications import notify_owner
from app.services.leads import save_lead
from app.ai.chat import ask_openai
from app.ai.tts import generate_tts_signed_url

@celery.task(bind=True, autoretry_for=(Exception,), retry_backoff=5, retry_kwargs={"max_retries": 3})
def process_voice_ai(from_number, business, user_speech):
    """
    1. Save user speech
    2. Generate AI reply (production wrapper)
    3. Save assistant reply
    4. Generate TTS signed URL
    5. Handle handoff / lead
    """
    # Save customer message
    save_voice_message(from_number, "user", user_speech)

    # Load conversation
    messages = load_voice_history(from_number, business)

    # AI response
    ai_reply = ask_openai(messages, business_id=business.get("id"))
    save_voice_message(from_number, "assistant", ai_reply)

    # Handoff
    if business["handoff_message"] in ai_reply:
        mark_completed(from_number)
        history = load_voice_history(from_number, business)
        save_lead(from_number, history)
        notify_owner(from_number, history)

    # TTS signed URL for playback
    signed_url = generate_tts_signed_url(ai_reply)
    return signed_url
