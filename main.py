import os
import socket
from fastapi import FastAPI, Request
from fastapi.responses import Response
from twilio.twiml.voice_response import VoiceResponse, Gather
from twilio.rest import Client
from google import genai
from google.genai import types

app = FastAPI()

TWILIO_SID = os.environ.get("TWILIO_SID")
TWILIO_TOKEN = os.environ.get("TWILIO_TOKEN")
JARVIS_NUMBER = os.environ.get("JARVIS_NUMBER")
MY_PHONE = os.environ.get("MY_PHONE")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
SERVER_URL = os.environ.get("SERVER_URL", "")

PC_MAC_ADDRESS = os.environ.get("PC_MAC_ADDRESS", "00:00:00:00:00:00")
HOME_IP = os.environ.get("HOME_IP", "127.0.0.1")

client_ai = genai.Client(api_key=GEMINI_API_KEY)

def wake_up_pc():
    """שולח חבילת Wake-on-LAN להדלקת המחשב הביתי"""
    mac_clean = PC_MAC_ADDRESS.replace(":", "").replace("-", "")
    magic_packet = b'\xff' * 6 + bytes.fromhex(mac_clean) * 16
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.sendto(magic_packet, (HOME_IP, 9))

@app.post("/incoming-call")
async def incoming_call():
    resp = VoiceResponse()
    gather = Gather(input="speech", action="/process-speech", language="he-IL", speechTimeout="auto")
    gather.say("שלום בוס, ג'ארוויס על הקו. איך אוכל לעזור?", language="he-IL")
    resp.append(gather)
    return Response(content=str(resp), media_type="application/xml")

@app.post("/morning-call")
async def morning_call_script():
    resp = VoiceResponse()
    gather = Gather(input="speech", action="/process-speech", language="he-IL", speechTimeout="auto")
    gather.say("בוקר טוב בוס! הגיע הזמן להתעורר. תרצה שאדליק לך את המחשב ואכין את המערכת?", language="he-IL")
    resp.append(gather)
    return Response(content=str(resp), media_type="application/xml")

@app.post("/process-speech")
async def process_speech(request: Request):
    form = await request.form()
    user_said = form.get("SpeechResult", "")
    resp = VoiceResponse()

    if not user_said:
        resp.say("לא שמעתי אותך, תוכל לחזור על זה?", language="he-IL")
        resp.redirect("/incoming-call")
        return Response(content=str(resp), media_type="application/xml")

    if any(word in user_said for word in ["תדליק", "להדליק", "תפעיל"]) and "מחשב" in user_said:
        wake_up_pc()
        reply = "שולח אות הדלקה למחשב הביתי שלך עכשיו. הוא יעלה תוך כחצי דקה."
    else:
        ai_res = client_ai.models.generate_content(
            model="gemini-2.5-flash",
            contents=user_said,
            config=types.GenerateContentConfig(
                system_instruction="אתה ג'ארוויס, עוזר אישי חכם בשיחת טלפון. ענה בעברית טבעית, קצרה וברורה (עד 2 משפטים) כי התשובה מוקראת בקול בטלפון."
            )
        )
        reply = ai_res.text

    gather = Gather(input="speech", action="/process-speech", language="he-IL", speechTimeout="auto")
    gather.say(reply, language="he-IL")
    resp.append(gather)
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
