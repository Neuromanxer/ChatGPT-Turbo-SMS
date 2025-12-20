# app/routes/sms.py
from flask import request
from twilio.twiml.messaging_response import MessagingResponse
from app.workers.tasks.channel_ai import process_ai_message
from app.services.business_cache import get_business_cached
from app.services.usage import record_usage, enforce_usage_limit
from app.middleware.twilio_validation import validate_twilio

@app.route("/sms", methods=["POST"])
def sms_reply():
    validate_twilio(request)
    from_number = request.form.get("From")
    to_number = request.form.get("To")
    user_msg = request.form.get("Body", "").strip()
    business = get_business_cached(to_number)

    if not business["ai_sms_enabled"]:
        resp = MessagingResponse()
        resp.message(business["handoff_message"])
        return str(resp)

    if not enforce_usage_limit(to_number, "sms", 1000):
        resp = MessagingResponse()
        resp.message("Your usage limit for today is reached.")
        return str(resp)

    record_usage(from_number, to_number, "sms")
    process_ai_message.delay(from_number, business, user_msg, channel="sms")

    resp = MessagingResponse()
    resp.message("Got it 👍 Processing your request now.")
    return str(resp)
