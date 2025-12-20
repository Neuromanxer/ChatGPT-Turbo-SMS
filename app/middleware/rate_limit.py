# middleware/rate_limit.py
from app.services.conversation_store import r

def rate_limit(phone, limit=10, window=60):
    key = f"rate:{phone}"
    count = r.incr(key)
    if count == 1:
        r.expire(key, window)
    return count <= limit
