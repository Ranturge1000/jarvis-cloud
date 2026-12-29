import os
import uuid
import socket
import requests
from fastapi import FastAPI, Request
from fastapi.responses import Response, FileResponse
from twilio.twiml.voice_response import VoiceResponse
from twilio.rest import Client
from google import genai
from google.genai import types
from gtts import gTTS

app = FastAPI()

TWILIO_SID = os.environ.get("TWILIO_SID")
TWILIO_TOKEN = os.environ.get("TWILIO_TOKEN")
JARVIS_NUMBER = os.environ.get("JARVIS_NUMBER")
MY_PHONE = os.environ.get("MY_PHONE")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
SERVER_URL = os.environ.get("SERVER_URL", "").rstrip("/")

PC_MAC_ADDRESS = os.environ.get("PC_MAC_ADDRESS", "00:00:00:00:00:00")
HOME_IP = os.environ.get("HOME_IP", "127.0.0.1")

client_ai = genai.Client(api_key=GEMINI_API_KEY)
os.makedirs("/tmp/tts", exist_ok=True)

def make_hebrew_audio_url(text: str) -> str:
    file_id = f"{uuid.uuid4().hex}.mp3"
    file_path = f"/tmp/tts/{file_id}"
    tts = gTTS(text=text, lang="iw")
    tts.save(file_path)
    return f"{SERVER_URL}/audio/{file_id}"

@app.get("/audio/{file_id}")
async def serve_audio(file_id: str):
    return FileResponse(f"/tmp/tts/{file_id}", media_type="audio/mpeg")

def wake_up_pc():
    mac_clean = PC_MAC_ADDRESS.replace(":", "").replace("-", "")
    magic_packet = b'\xff' * 6 + bytes.fromhex(mac_clean) * 16
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.sendto(magic_packet, (HOME_IP, 9))

def ask_jarvis_with_audio(audio_bytes: bytes) -> str:
    res = client_ai.models.generate_content(
        model="gemini-2.5-flash",
        contents=[
            types.Part.from_bytes(data=audio_bytes, mime_type="audio/wav"),
            "המשתמש דיבר אליך בעברית בשיחת טלפון. אם הוא ביקש להדליק את המחשב, התחל את התשובה במילה WAKE_PC. ענה בעברית טבעית, קצרה וחדה (עד 2 משפטים)."
        ],
        config=types.GenerateContentConfig(
            system_instruction="אתה ג'ארוויס, העוזר האישי של רן. דבר איתו בשיחת טלפון בסגנון חברי, חכם וקצר."
        )
    )
    return res.text.strip()

@app.post("/incoming-call")
async def incoming_call():
    resp = VoiceResponse()
    resp.play(make_hebrew_audio_url("שלום בוס, ג'ארוויס על הקו. דבר אליי אחרי הצפצוף."))
    resp.record(action="/process-audio", max_length=15, timeout=3, play_beep=True)
    return Response(content=str(resp), media_type="application/xml")

@app.post("/morning-call")
async def morning_call_script():
    resp = VoiceResponse()
    resp.play(make_hebrew_audio_url("בוקר טוב רן! הגיע הזמן להתעורר. תרצה שאדליק לך את המחשב?"))
    resp.record(action="/process-audio", max_length=15, timeout=3, play_beep=True)
    return Response(content=str(resp), media_type="application/xml")

@app.post("/process-audio")
async def process_audio(request: Request):
    form = await request.form()
    recording_url = form.get("RecordingUrl")
    resp = VoiceResponse()

    if not recording_url:
        resp.play(make_hebrew_audio_url("לא שמעתי כלום בוס, דבר אחרי הצפצוף."))
        resp.record(action="/process-audio", max_length=15, timeout=3, play_beep=True)
        return Response(content=str(resp), media_type="application/xml")

    audio_data = requests.get(f"{recording_url}.wav", auth=(TWILIO_SID, TWILIO_TOKEN)).content
    reply = ask_jarvis_with_audio(audio_data)

    if "WAKE_PC" in reply:
        wake_up_pc()
        reply = reply.replace("WAKE_PC", "").strip() or "שולח פקודת הדלקה למחשב שלך עכשיו."

    resp.play(make_hebrew_audio_url(reply))
    resp.record(action="/process-audio", max_length=15, timeout=3, play_beep=True)
    return Response(content=str(resp), media_type="application/xml")

@app.get("/call-me-now")
async def call_me_now():
    twilio_client = Client(TWILIO_SID, TWILIO_TOKEN)
    twilio_client.calls.create(
        to=MY_PHONE,
        from_=JARVIS_NUMBER,
        url=f"{SERVER_URL}/incoming-call"
    )
    return {"status": "ג'ארוויס מחייג אליך עכשיו..."}

@app.get("/trigger-wakeup")
async def trigger_wakeup():
    twilio_client = Client(TWILIO_SID, TWILIO_TOKEN)
    twilio_client.calls.create(
        to=MY_PHONE,
        from_=JARVIS_NUMBER,
        url=f"{SERVER_URL}/morning-call"
    )
    return {"status": "שיחת בוקר יצאה לדרך!"}
