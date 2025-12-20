# middleware/twilio_validation.py
import os
from twilio.request_validator import RequestValidator
from flask import abort

validator = RequestValidator(os.environ["TWILIO_AUTH_TOKEN"])

def validate_twilio(request):
    signature = request.headers.get("X-Twilio-Signature", "")
    if not validator.validate(request.url, request.form, signature):
        abort(403)
