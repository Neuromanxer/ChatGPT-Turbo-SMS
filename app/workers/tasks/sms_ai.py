from app.workers.celery_app import celery
from app.services.business_cache import get_business_cached
from app.services.conversation_store import save_message, load_conversation, mark_completed
from app.services.leads import save_lead
from app.services.notifications import notify_owner
from app.ai.chat import ask_openai
from app.services.usage import record_usage

@celery.task(bind=True, autoretry_for=(Exception,), retry_backoff=5, retry_kwargs={"max_retries": 3})
def process_sms_ai(self, from_number, to_number, user_message):
    business = get_business_cached(to_number)

    if not business["ai_sms_enabled"]:
        return business["handoff_message"]

    # Track usage
    record_usage(from_number, to_number, "sms")

    # Save user message
    save_message(from_number, "user", user_message)

    # AI reply via production wrapper
    messages = load_conversation(from_number, business)
    reply = ask_openai(messages, business_id=business.get("id"))

    save_message(from_number, "assistant", reply)

    # Handoff
    if business["handoff_message"] in reply:
        mark_completed(from_number)
        history = load_conversation(from_number, business)
        save_lead(from_number, history)
        notify_owner(from_number, history)

    return reply
