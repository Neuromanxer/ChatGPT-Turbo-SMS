# services/conversation_store.py
import json
import redis

r = redis.Redis.from_url(os.environ["REDIS_URL"], decode_responses=True)

MAX_HISTORY = 10

def add_message(phone, role, content):
    key = f"conv:{phone}"
    r.lpush(key, json.dumps({"role": role, "content": content}))
    r.ltrim(key, 0, MAX_HISTORY - 1)
    r.expire(key, 86400)

def get_messages(phone, system_prompt):
    key = f"conv:{phone}"
    msgs = r.lrange(key, 0, -1)
    msgs = [json.loads(m) for m in reversed(msgs)]
    return [{"role": "system", "content": system_prompt}] + msgs

def mark_completed(phone):
    r.setex(f"done:{phone}", 86400, "1")

def is_completed(phone):
    return r.exists(f"done:{phone}")
# app/services/conversation_store.py
from collections import defaultdict
from app.db.session import SessionLocal
from app.db.models import ConversationMessage

# In-memory fallback (for fast access; optional Redis in prod)
conversation_history = defaultdict(list)

def load_conversation(phone_number, business):
    return conversation_history[phone_number]

def save_message(phone_number, role, content):
    conversation_history[phone_number].append({"role": role, "content": content})
    # Persist to DB
    session = SessionLocal()
    session.add(ConversationMessage(
        phone_number=phone_number,
        role=role,
        content=content
    ))
    session.commit()
    session.close()

def is_completed(phone_number):
    return any(msg.get("handoff") for msg in conversation_history[phone_number])

def mark_completed(phone_number):
    conversation_history[phone_number].append({"handoff": True})
