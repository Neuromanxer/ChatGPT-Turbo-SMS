# app/billing/webhook.py
import stripe
import os
from flask import request, abort
from app.db.session import SessionLocal
from app.db.models import Business

endpoint_secret = os.environ["STRIPE_WEBHOOK_SECRET"]

def handle_stripe_webhook():
    payload = request.data
    sig = request.headers.get("Stripe-Signature")

    try:
        event = stripe.Webhook.construct_event(
            payload, sig, endpoint_secret
        )
    except Exception:
        abort(400)

    session = SessionLocal()

    if event["type"] == "checkout.session.completed":
        data = event["data"]["object"]

        business = (
            session.query(Business)
            .filter(Business.stripe_customer_id == data["customer"])
            .first()
        )

        business.subscription_status = "active"
        business.stripe_subscription_id = data["subscription"]
        business.ai_sms_enabled = True

    elif event["type"] == "customer.subscription.deleted":
        sub = event["data"]["object"]
        business = (
            session.query(Business)
            .filter(Business.stripe_subscription_id == sub["id"])
            .first()
        )

        business.subscription_status = "inactive"
        business.ai_sms_enabled = False
        business.ai_call_enabled = False

    session.commit()
    session.close()

    return "", 200
