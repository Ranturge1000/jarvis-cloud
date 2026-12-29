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

# קול בריטי גברי בסגנון JARVIS
VOICE_NAME = "Google.en-GB-Wavenet-B"

def wake_up_pc():
    mac_clean = PC_MAC_ADDRESS.replace(":", "").replace("-", "")
    magic_packet = b'\xff' * 6 + bytes.fromhex(mac_clean) * 16
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.sendto(magic_packet, (HOME_IP, 9))

@app.api_route("/incoming-call", methods=["GET", "POST"])
async def incoming_call():
    resp = VoiceResponse()
    gather = Gather(input="speech", action="/process-speech", method="POST", language="en-US", speechTimeout="auto")
    gather.say("At your service, sir. Jarvis online. How may I assist you?", voice=VOICE_NAME, language="en-GB")
    resp.append(gather)
    resp.redirect("/incoming-call")
    return Response(content=str(resp), media_type="application/xml")

@app.api_route("/morning-call", methods=["GET", "POST"])
async def morning_call_script():
    resp = VoiceResponse()
    gather = Gather(input="speech", action="/process-speech", method="POST", language="en-US", speechTimeout="auto")
    gather.say("Good morning, sir. It is time to wake up. Shall I power on your workstation and prepare your systems?", voice=VOICE_NAME, language="en-GB")
    resp.append(gather)
    resp.redirect("/incoming-call")
    return Response(content=str(resp), media_type="application/xml")

@app.api_route("/process-speech", methods=["GET", "POST"])
async def process_speech(request: Request):
    form = await request.form()
    user_said = form.get("SpeechResult", "").strip()
    resp = VoiceResponse()

    if not user_said:
        gather = Gather(input="speech", action="/process-speech", method="POST", language="en-US", speechTimeout="auto")
        gather.say("I did not quite catch that, sir. Could you repeat?", voice=VOICE_NAME, language="en-GB")
        resp.append(gather)
        return Response(content=str(resp), media_type="application/xml")

    lower_said = user_said.lower()
    if any(w in lower_said for w in ["turn on", "wake", "start", "boot"]) and any(d in lower_said for d in ["pc", "computer", "workstation", "system"]):
        wake_up_pc()
        reply = "Right away, sir. Sending the wake signal to your workstation now. It should be online within thirty seconds."
    else:
        try:
            client_ai = genai.Client(api_key=GEMINI_API_KEY)
            ai_res = client_ai.models.generate_content(
                model="gemini-2.5-flash",
                contents=user_said,
                config=types.GenerateContentConfig(
                    system_instruction="You are JARVIS, Tony Stark's witty, polite British AI butler, speaking on a phone call with Ran. Keep replies natural, concise (1 to 2 sentences max), and call him 'sir' or 'boss'."
                )
            )
            reply = ai_res.text.strip()
        except Exception as e:
            print("GEMINI ERROR:", str(e))
            reply = f"I heard you say {user_said}, sir, however there seems to be an issue with my Gemini API key on the cloud server."

    gather = Gather(input="speech", action="/process-speech", method="POST", language="en-US", speechTimeout="auto")
    gather.say(reply, voice=VOICE_NAME, language="en-GB")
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
    return {"status": "Jarvis is calling you now, sir..."}

@app.get("/trigger-wakeup")
async def trigger_wakeup(request: Request):
    base_url = str(request.base_url).rstrip("/").replace("http://", "https://")
    twilio_client = Client(TWILIO_SID, TWILIO_TOKEN)
    twilio_client.calls.create(
        to=MY_PHONE,
        from_=JARVIS_NUMBER,
        url=f"{base_url}/morning-call"
    )
    return {"status": "Morning wake-up call initiated!"}
