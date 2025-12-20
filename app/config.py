# app/config.py
import os
from dotenv import load_dotenv

load_dotenv()

MAX_HISTORY = 10

TWILIO_ACCOUNT_SID = os.environ["TWILIO_ACCOUNT_SID"]
TWILIO_AUTH_TOKEN = os.environ["TWILIO_AUTH_TOKEN"]
OPENAI_API_KEY = os.environ["OPENAI_API_KEY"]
