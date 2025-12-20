from flask import request
from twilio.twiml.voice_response import VoiceResponse, Gather, Play
from app.services.business_cache import get_business_cached
from app.services.usage import record_usage, enforce_usage_limit
from app.middleware.twilio_validation import validate_twilio
from app.workers.tasks.channel_ai import process_ai_message
import redis
import os
from celery.result import AsyncResult

r = redis.Redis.from_url(os.environ["REDIS_URL"], decode_responses=True)
VOICE_URL_TTL = 60 * 5  # 5 minutes

@app.route("/voice", methods=["POST"])
def voice_reply():
    """
    Twilio webhook to capture user speech and start async TTS generation.
    """
    validate_twilio(request)

    from_number = request.values.get("From")
    to_number = request.values.get("To")
    user_speech = request.values.get("SpeechResult")
    business = get_business_cached(to_number)

    if not business["ai_call_enabled"]:
        resp = VoiceResponse()
        resp.say("Please hold while we connect you to a human.")
        return str(resp)

    if not user_speech:
        resp = VoiceResponse()
        gather = Gather(input="speech", action="/voice", method="POST", speechTimeout="auto")
        gather.say("Please say your request after the beep.")
        resp.append(gather)
        return str(resp)

    # Rate limit / usage
    if not enforce_usage_limit(to_number, "voice", limit=500):
        resp = VoiceResponse()
        resp.say("Your daily usage limit has been reached. Please try again tomorrow.")
        return str(resp)

    record_usage(from_number, to_number, "voice")

    # Fire-and-forget Celery task
    task = process_ai_message.delay(from_number, business, user_speech, channel="voice")

    # Store task ID in Redis keyed by caller
    redis_key = f"voice_task:{from_number}"
    r.setex(redis_key, VOICE_URL_TTL, task.id)

    # Respond immediately with a redirect to polling endpoint
    resp = VoiceResponse()
    resp.say("Processing your request. Please wait while we generate the audio.")
    resp.redirect(f"/voice/result?from_number={from_number}")
    return str(resp)


@app.route("/voice/result", methods=["POST", "GET"])
def voice_result():
    """
    Polling endpoint for Twilio to check if TTS is ready.
    Returns <Play> when signed URL is ready.
    """
    from_number = request.values.get("From") or request.args.get("from_number")
    redis_key = f"voice_task:{from_number}"
    task_id = r.get(redis_key)

    resp = VoiceResponse()

    if not task_id:
        resp.say("Sorry, your audio is not ready. Please try again later.")
        return str(resp)

    task_result = AsyncResult(task_id)

    if not task_result.ready():
        # Still processing, redirect back after short pause
        resp.pause(length=2)
        resp.redirect(f"/voice/result?from_number={from_number}")
        return str(resp)

    # TTS ready, play the signed URL
    signed_url = task_result.result
    resp.play(signed_url)

    # Cleanup Redis
    r.delete(redis_key)

    return str(resp)
