# app/billing/checkout.py
import stripe
from app.db.session import SessionLocal
from app.db.models import Business

def create_checkout_session(business_id, price_id, success_url, cancel_url):
    session = SessionLocal()
    business = session.query(Business).get(business_id)

    checkout = stripe.checkout.Session.create(
        customer=business.stripe_customer_id,
        payment_method_types=["card"],
        mode="subscription",
        line_items=[{"price": price_id, "quantity": 1}],
        success_url=success_url,
        cancel_url=cancel_url,
    )

    session.close()
    return checkout.url
