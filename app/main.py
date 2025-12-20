from flask import Flask, request
from twilio.twiml.messaging_response import MessagingResponse
from twilio.twiml.voice_response import VoiceResponse, Gather
import tempfile

from app.prompts.system import build_system_prompt
from app.services.conversation_store import (
    add_message, get_messages, is_completed, mark_completed
)
from app.services.leads import save_lead
from app.services.notifications import notify_owner
from app.ai.openai_chat import ask_openai
from app.middleware.twilio_validation import validate_twilio
from app.middleware.rate_limit import rate_limit
from app.services.business_loader import load_business_by_twilio_number
from app.prompts.system import build_system_prompt
from app.workers.tasks.sms_ai import process_sms_ai

app = Flask(__name__)

BUSINESS_CONFIG = {
    "name": "Golden Dragon",
    "type": "chinese_takeout",
    "questions": [
        "Is this for pickup or delivery?",
        "What would you like to order?"
    ],
    "handoff_message": "Thanks! A human will confirm shortly."
}

SYSTEM_PROMPT = build_system_prompt(BUSINESS_CONFIG)
from app.services.usage import record_usage, enforce_usage_limit

@app.route("/sms", methods=["POST"])
def sms_reply():
    validate_twilio(request)

    from_number = request.form.get("From")
    to_number = request.form.get("To")
    user_msg = request.form.get("Body", "").strip()

    if not user_msg:
        return ""

    # ✅ Rate limit check
    if not enforce_usage_limit(to_number, "sms", limit=1000):
        resp = MessagingResponse()
        resp.message("Your usage limit for today is reached.")
        return str(resp)

    # ✅ Enqueue async worker
    task = process_sms_ai.delay(from_number, to_number, user_msg)

    # ✅ Immediate response
    resp = MessagingResponse()
    resp.message("Got it 👍 Processing your request now.")
    return str(resp)

@app.route("/voice", methods=["POST"])
def voice_reply():
    validate_twilio(request)

    from_number = request.values.get("From")
    to_number = request.values.get("To")

    from app.services.business_cache import get_business_cached

    business = get_business_cached(to_number)


    if not business["ai_call_enabled"]:
        resp = VoiceResponse()
        resp.say("Please hold while we connect you to a human.")
        return str(resp)

    system_prompt = build_system_prompt(business)

    user_speech = request.values.get("SpeechResult")
    if user_speech:
        add_message(from_number, "user", user_speech)

    messages = get_messages(from_number, system_prompt)
    gpt_reply = ask_openai(messages)
    add_message(from_number, "assistant", gpt_reply)

    # (TTS logic unchanged)
