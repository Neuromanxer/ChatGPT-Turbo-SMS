# tests/e2e_test.py
import os
import time
import requests
import redis
from urllib.parse import urlparse

# ==========================
# Configuration
# ==========================
BASE_URL = os.environ.get("APP_URL", "http://localhost:8000")
REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379/0")
TO_NUMBER = "+15559876543"
FROM_NUMBER = "+15551231234"

r = redis.Redis.from_url(REDIS_URL, decode_responses=True)
USAGE_WINDOW = 24*60*60  # 24h

# ==========================
# Helper functions
# ==========================
def check_usage(channel="sms"):
    key = f"usage:{TO_NUMBER}:{channel}:{int(time.time()//USAGE_WINDOW)}"
    count = r.get(key)
    return int(count) if count else 0

def test_sms(message="Hello! I want to order food"):
    payload = {
        "From": FROM_NUMBER,
        "To": TO_NUMBER,
        "Body": message
    }
    resp = requests.post(f"{BASE_URL}/sms", data=payload)
    print("SMS response:", resp.text)
    return resp

def test_voice(speech="I would like a large pizza"):
    payload = {
        "From": FROM_NUMBER,
        "To": TO_NUMBER,
        "SpeechResult": speech
    }
    resp = requests.post(f"{BASE_URL}/voice", data=payload)
    print("Voice response (placeholder Say):", resp.text)
    return resp

def simulate_conversation():
    print("=== Testing SMS flow ===")
    resp_sms = test_sms()
    print("Usage counter:", check_usage("sms"))

    print("\n=== Testing Voice flow ===")
    resp_voice = test_voice()

    print("\n=== Polling for Celery TTS completion ===")
    # Assuming you have a simple endpoint to fetch TTS signed URL by phone number
    tts_url = None
    for _ in range(20):  # 20 retries, 3s apart = 1 min max wait
        r = requests.get(f"{BASE_URL}/voice/audio?from_number={FROM_NUMBER}")
        if r.status_code == 200 and "signed_url" in r.json():
            tts_url = r.json()["signed_url"]
            break
        time.sleep(3)

    if tts_url:
        print("TTS signed URL ready:", tts_url)
        # Optionally check if URL is reachable
        url_resp = requests.get(tts_url)
        print("Signed URL reachable:", url_resp.status_code == 200)
    else:
        print("TTS URL not ready after polling")

    print("\n=== Final usage counters ===")
    print("SMS:", check_usage("sms"))
    print("Voice:", check_usage("voice"))

# ==========================
# Run the simulation
# ==========================
if __name__ == "__main__":
    simulate_conversation()
