import os
from dotenv import load_dotenv
from flask import Flask, request
from twilio.twiml.messaging_response import MessagingResponse
from openai import OpenAI


BUSINESS_CONFIG = {
    "name": "Golden Dragon Chinese Takeout",
    "type": "chinese_takeout",
    "goal": "Recover missed calls and collect food orders via SMS",
    "questions": [
        "Is this for pickup or delivery?",
        "What would you like to order?",
        "What time would you like to pick it up?"
    ],
    "handoff_message": "Thanks! We’ve received your message and will confirm shortly."
}
from collections import defaultdict

conversation_history = defaultdict(list)

# Load environment variables from .env file
load_dotenv()

app = Flask(__name__)
MAX_HISTORY = 10

# Set up your Twilio credentials and OpenAI API key
twilio_account_sid = os.environ["TWILIO_ACCOUNT_SID"]
twilio_auth_token = os.environ["TWILIO_AUTH_TOKEN"]
client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])

SYSTEM_PROMPT = f"""
You are an SMS assistant for a local business.

Business name: {BUSINESS_CONFIG['name']}
Business type: {BUSINESS_CONFIG['type']}

Your job:
- Politely respond to customers who text the business
- Collect information needed to help staff respond
- Ask questions one at a time
- Be concise and friendly

IMPORTANT RULES:
- Do NOT confirm orders
- Do NOT take payments
- Do NOT guarantee availability or prices
- Always say a human will confirm

Ask ONLY the following questions, in order:
{chr(10).join(f"- {q}" for q in BUSINESS_CONFIG['questions'])}

Ask one question per message.

Once all questions are answered:
- Do NOT ask more questions
- Respond ONLY with the following message:

"{BUSINESS_CONFIG['handoff_message']}"
"""
def notify_owner(phone_number, history):
    """Prints a structured lead report to the console."""
    print("\n" + "!"*40)
    print(f"🚨 NEW ORDER LEAD FROM: {phone_number}")
    print("-" * 40)
    for msg in history:
        role = "Customer" if msg['role'] == "user" else "Assistant"
        print(f"{role}: {msg['content']}")
    print("!"*40 + "\n")

@app.route("/sms", methods=["POST"])
def sms_reply():
    # 1. NORMALIZE INPUT (Strip whitespace/newlines)
    user_msg = request.form.get("Body", "").strip()
    from_number = request.form.get("From")

    # 2. PROTECT AGAINST EMPTY MESSAGES
    # If the user sends an image without text or an accidental blank message, 
    # we return an empty response so we don't waste API credits or crash.
    if not user_msg:
        return ""

    # 3. APPEND USER MESSAGE
    conversation_history[from_number].append({
        "role": "user",
        "content": user_msg
    })

    # 4. LOG CONVERSATIONS (The "Gold" for selling)
    # This prints the current state of the database to your terminal
    print(f"\n--- Current History for {from_number} ---")
    print(conversation_history[from_number])
    print("------------------------------------------\n")

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        *conversation_history[from_number]
    ]

    response = client.chat.completions.create(
        model="gpt-5-mini",  # <- change this line
        messages=messages
    )


    gpt_reply = response.choices[0].message.content

    # 5. SAVE ASSISTANT REPLY (Fixed the previous user_msg bug)
    conversation_history[from_number].append({
        "role": "assistant",
        "content": gpt_reply
    })

    # 6. TRIGGER NOTIFICATION (Fix 3)
    if BUSINESS_CONFIG["handoff_message"] in gpt_reply:
        notify_owner(from_number, conversation_history[from_number])

    conversation_history[from_number] = conversation_history[from_number][-MAX_HISTORY:]

    twiml = MessagingResponse()
    twiml.message(gpt_reply)
    return str(twiml)

if __name__ == "__main__":
    app.run(debug=True)
@app.route("/voice", methods=["POST"])
def voice_reply():
    from_number = request.values.get("From")
    user_speech = request.values.get("SpeechResult")  # Twilio speech recognition result

    if user_speech:
        conversation_history[from_number].append({"role":"user","content":user_speech})

    messages = [{"role":"system","content":SYSTEM_PROMPT}] + conversation_history[from_number]

    # GPT chat completion
    response = client.chat.completions.create(
        model="gpt-5-mini",
        messages=messages,
        temperature=1
    )
    gpt_reply = response.choices[0].message.content
    conversation_history[from_number].append({"role":"assistant","content":gpt_reply})
    conversation_history[from_number] = conversation_history[from_number][-MAX_HISTORY:]

    if BUSINESS_CONFIG["handoff_message"] in gpt_reply:
        notify_owner(from_number, conversation_history[from_number])

    # Generate TTS audio using OpenAI TTS model
    tts_audio = client.audio.speech.create(
        model="gpt-4o-mini-tts",
        voice="alloy",
        input=gpt_reply
    )

    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3")
    tmp.write(tts_audio.audio)
    tmp.close()

    # Twilio response with <Play> + <Gather> to capture next speech input
    resp = VoiceResponse()
    gather = Gather(
        input="speech",
        action="/voice",
        method="POST",
        speechTimeout="auto"
    )
    gather.play(tmp.name)
    resp.append(gather)
    return str(resp)


# ------------------- Run -------------------
if __name__ == "__main__":
    app.run(debug=True)