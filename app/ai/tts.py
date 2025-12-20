# app/ai/tts.py
import tempfile
import os
from openai import OpenAI
from app.services.storage import upload_to_s3_signed  # implement this

client = OpenAI()

def generate_tts_signed_url(text) -> str:
    """
    Generate TTS audio and upload to S3.
    Returns signed URL.
    """
    # Generate temp MP3
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3")
    audio = client.audio.speech.create(
        model="gpt-4o-mini-tts",
        voice="alloy",
        input=text
    )
    tmp.write(audio.audio)
    tmp.close()

    # Upload to S3 / R2
    signed_url = upload_to_s3_signed(tmp.name)

    # Remove temp file
    os.remove(tmp.name)

    return signed_url
