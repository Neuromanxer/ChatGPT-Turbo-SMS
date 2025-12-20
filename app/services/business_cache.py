# app/services/business_cache.py
import json
import redis
import os
from app.services.business_loader import load_business_by_twilio_number

r = redis.Redis.from_url(os.environ["REDIS_URL"], decode_responses=True)

CACHE_TTL = 300  # 5 minutes

def get_business_cached(twilio_number: str) -> dict:
    key = f"biz:{twilio_number}"

    cached = r.get(key)
    if cached:
        return json.loads(cached)

    business = load_business_by_twilio_number(twilio_number)

    r.setex(key, CACHE_TTL, json.dumps(business))
    return business
# app/services/usage.py
import time
import redis
import json
from app.db.session import SessionLocal
from app.db.models import Business, UsageEvent
import os

# Redis for fast counters
r = redis.Redis.from_url(os.environ["REDIS_URL"], decode_responses=True)

# Config
USAGE_WINDOW = 60 * 60 * 24  # 24h for daily usage
REDIS_KEY_PREFIX = "usage"

def record_usage(from_number: str, to_number: str, channel: str = "sms"):
    """
    Record usage for a business.
    1. Increment Redis counter for rate limiting / monitoring
    2. Persist in DB for Stripe metering / billing
    """

    # Redis counter
    redis_key = f"{REDIS_KEY_PREFIX}:{to_number}:{channel}:{int(time.time() // USAGE_WINDOW)}"
    r.incr(redis_key)
    r.expire(redis_key, USAGE_WINDOW + 60)

    # Persistent DB logging
    session = SessionLocal()
    try:
        business = session.query(Business).filter_by(phone_number=to_number).first()
        if not business:
            return

        event = UsageEvent(
            business_id=business.id,
            channel=channel,
            from_number=from_number,
            timestamp=int(time.time())
        )
        session.add(event)
        session.commit()
    finally:
        session.close()


def get_usage_summary(to_number: str, channel: str = "sms"):
    """
    Returns today's usage count for a business.
    """
    redis_key = f"{REDIS_KEY_PREFIX}:{to_number}:{channel}:{int(time.time() // USAGE_WINDOW)}"
    count = r.get(redis_key)
    return int(count) if count else 0


def enforce_usage_limit(to_number: str, channel: str = "sms", limit: int = 1000) -> bool:
    """
    Returns True if under limit, False if exceeded.
    """
    count = get_usage_summary(to_number, channel)
    return count < limit
