# app/ai/openai_chat.py
import time
import logging
import random
import uuid
from openai import OpenAI
from openai.error import Timeout, APIError

from app.services.usage import record_usage, get_usage_summary, enforce_usage_limit

client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])

MAX_TOKENS_PER_REQUEST = 1000
PER_BUSINESS_DAILY_LIMIT = 2000  # example daily token limit per business
MAX_RETRIES = 3
TIMEOUT = 15  # seconds

logger = logging.getLogger("openai")


class CircuitBreaker:
    """Simple circuit breaker to prevent repeated failing calls"""
    def __init__(self, max_failures=5, reset_time=60):
        self.failures = 0
        self.max_failures = max_failures
        self.reset_time = reset_time
        self.last_failure_time = None
        self.open = False

    def record_failure(self):
        self.failures += 1
        self.last_failure_time = time.time()
        if self.failures >= self.max_failures:
            self.open = True
            logger.warning("OpenAI circuit breaker opened!")

    def can_request(self):
        if not self.open:
            return True
        if time.time() - self.last_failure_time > self.reset_time:
            self.failures = 0
            self.open = False
            return True
        return False


circuit_breaker = CircuitBreaker()


def ask_openai(messages, business_id=None, request_id=None):
    """
    Calls OpenAI GPT safely with retries, timeouts, circuit breaker, and token logging.
    """
    if request_id is None:
        request_id = str(uuid.uuid4())

    if business_id and not enforce_usage_limit(business_id, "tokens", PER_BUSINESS_DAILY_LIMIT):
        logger.warning({"event": "usage_limit_exceeded", "business_id": business_id})
        return "Sorry, your usage limit has been reached for today."

    if not circuit_breaker.can_request():
        logger.warning({"event": "circuit_breaker_open", "request_id": request_id})
        return "Sorry, the AI service is temporarily unavailable. Please try again later."

    for attempt in range(MAX_RETRIES):
        try:
            start_time = time.time()
            resp = client.chat.completions.create(
                model="gpt-5-mini",
                messages=messages,
                max_tokens=MAX_TOKENS_PER_REQUEST,
                timeout=TIMEOUT,
            )
            latency_ms = int((time.time() - start_time) * 1000)
            tokens_used = resp.usage.total_tokens

            logger.info({
                "event": "openai_response",
                "business_id": business_id,
                "request_id": request_id,
                "latency_ms": latency_ms,
                "tokens": tokens_used,
            })

            # Record usage for billing / metering
            if business_id:
                record_usage("ai", business_id, tokens_used)

            return resp.choices[0].message.content

        except (Timeout, APIError) as e:
            circuit_breaker.record_failure()
            wait = (2 ** attempt) + random.uniform(0, 1)  # exponential backoff + jitter
            logger.warning({
                "event": "openai_retry",
                "error": str(e),
                "attempt": attempt + 1,
                "wait_s": wait,
                "request_id": request_id,
            })
            time.sleep(wait)

    logger.error({"event": "openai_failed", "request_id": request_id})
    return "Sorry, we had a temporary issue. Please try again later."
import redis
import time
from functools import wraps
from flask import jsonify
r = redis.Redis.from_url(os.environ["REDIS_URL"])

def openai_circuit_breaker(func):
    @wraps(func)
    def wrapper(user_id, *args, **kwargs):
        key = f"openai_rate:{user_id}"
        data = r.hgetall(key) or {}
        now = time.time()

        count = int(data.get("count", 0))
        first_call = float(data.get("first_call", now))
        blocked_until = float(data.get("blocked_until", 0))

        if now < blocked_until:
            return jsonify({"error": "Rate limit exceeded"}), 429

        if now - first_call > 60:
            count = 0
            first_call = now

        count += 1

        if count > MAX_CALLS_PER_MINUTE:
            blocked_until = now + COOLDOWN_SECONDS
            r.hmset(key, {"count": count, "first_call": first_call, "blocked_until": blocked_until})
            r.expire(key, COOLDOWN_SECONDS)
            return jsonify({"error": f"Too many requests. Wait {COOLDOWN_SECONDS}s"}), 429

        r.hmset(key, {"count": count, "first_call": first_call, "blocked_until": blocked_until})
        r.expire(key, 60)
        try:
            return func(user_id, *args, **kwargs)
        except Exception as e:
            return jsonify({"error": "OpenAI request failed", "details": str(e)}), 500

    return wrapper
