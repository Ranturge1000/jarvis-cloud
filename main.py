import os
import socket
from fastapi import FastAPI, Request
from fastapi.responses import Response
from twilio.twiml.voice_response import VoiceResponse, Gather
from twilio.rest import Client
from google import genai
from google.genai import types

app = FastAPI()

TWILIO_SID = os.environ.get("TWILIO_SID", "").strip()
TWILIO_TOKEN = os.environ.get("TWILIO_TOKEN", "").strip()
JARVIS_NUMBER = os.environ.get("JARVIS_NUMBER", "").strip()
MY_PHONE = os.environ.get("MY_PHONE", "").strip()
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()

PC_MAC_ADDRESS = os.environ.get("PC_MAC_ADDRESS", "00:00:00:00:00:00").strip()
HOME_IP = os.environ.get("HOME_IP", "127.0.0.1").strip()

client_ai = genai.Client(api_key=GEMINI_API_KEY)
VOICE_NAME = "Google.he-IL-Wavenet-A"

def wake_up_pc():
    mac_clean = PC_MAC_ADDRESS.replace(":", "").replace("-", "")
    magic_packet = b'\xff' * 6 + bytes.fromhex(mac_clean) * 16
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.sendto(magic_packet, (HOME_IP, 9))

@app.api_route("/incoming-call", methods=["GET", "POST"])
async def incoming_call():
    resp = VoiceResponse()
    gather = Gather(input="speech", action="/process-speech", method="POST", language="he-IL", speechTimeout="auto")
    gather.say("שלום בוס, ג'ארוויס על הקו. איך אוכל לעזור?", voice=VOICE_NAME, language="he-IL")
    resp.append(gather)
    resp.redirect("/incoming-call")
    return Response(content=str(resp), media_type="application/xml")

@app.api_route("/morning-call", methods=["GET", "POST"])
async def morning_call_script():
    resp = VoiceResponse()
    gather = Gather(input="speech", action="/process-speech", method="POST", language="he-IL", speechTimeout="auto")
    gather.say("בוקר טוב רן! הגיע הזמן להתעורר. תרצה שאדליק לך את המחשב?", voice=VOICE_NAME, language="he-IL")
    resp.append(gather)
    resp.redirect("/incoming-call")
    return Response(content=str(resp), media_type="application/xml")

@app.api_route("/process-speech", methods=["GET", "POST"])
async def process_speech(request: Request):
    form = await request.form()
    user_said = form.get("SpeechResult", "").strip()
    resp = VoiceResponse()

    if not user_said:
        gather = Gather(input="speech", action="/process-speech", method="POST", language="he-IL", speechTimeout="auto")
        gather.say("לא שמעתי אותך, תוכל לחזור על זה?", voice=VOICE_NAME, language="he-IL")
        resp.append(gather)
        return Response(content=str(resp), media_type="application/xml")

    if any(w in user_said for w in ["תדליק", "להדליק", "תפעיל"]) and "מחשב" in user_said:
        wake_up_pc()
        reply = "שולח פקודת הדלקה למחשב שלך עכשיו."
    else:
        ai_res = client_ai.models.generate_content(
            model="gemini-2.5-flash",
            contents=user_said,
            config=types.GenerateContentConfig(
                system_instruction="אתה ג'ארוויס, העוזר האישי של רן בשיחת טלפון. ענה בעברית טבעית, קצרה וחדה (עד 2 משפטים)."
            )
        )
        reply = ai_res.text.strip()

    gather = Gather(input="speech", action="/process-speech", method="POST", language="he-IL", speechTimeout="auto")
    gather.say(reply, voice=VOICE_NAME, language="he-IL")
    resp.append(gather)
    return Response(content=str(resp), media_type="application/xml")

@app.get("/call-me-now")
async def call_me_now(request: Request):
    base_url = str(request.base_url).rstrip("/").replace("http://", "https://")
    twilio_client = Client(TWILIO_SID, TWILIO_TOKEN)
    twilio_client.calls.create(
        to=MY_PHONE,
        from_=JARVIS_NUMBER,
        url=f"{base_url}/incoming-call"
    )
    return {"status": "ג'ארוויס מחייג אליך עכשיו...", "url_used": f"{base_url}/incoming-call"}

@app.get("/trigger-wakeup")
async def trigger_wakeup(request: Request):
    base_url = str(request.base_url).rstrip("/").replace("http://", "https://")
    twilio_client = Client(TWILIO_SID, TWILIO_TOKEN)
    twilio_client.calls.create(
        to=MY_PHONE,
        from_=JARVIS_NUMBER,
        url=f"{base_url}/morning-call"
    )
    return {"status": "שיחת בוקר יצאה לדרך!"}
