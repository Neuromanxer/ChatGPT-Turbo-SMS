# app/billing/stripe_client.py
import stripe
import os

stripe.api_key = os.environ["STRIPE_SECRET_KEY"]
