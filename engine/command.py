import re
import pyttsx3
import requests
import speech_recognition as sr
import eel
import time
from engine.config import OPENWEATHER_API_KEY


def speak(text):
    text = str(text)

    # Phonetic normalization: ensure J.A.R.V.I.S. is pronounced as a single natural word "Jarvis"
    speech_text = text
    for pattern in ["J.A.R.V.I.S.", "J.A.R.V.I.S", "j.a.r.v.i.s.", "j.a.r.v.i.s", "J-A-R-V-I-S"]:
        speech_text = speech_text.replace(pattern, "Jarvis")
    speech_text = re.sub(r'\bJ[\s\.\-]+A[\s\.\-]+R[\s\.\-]+V[\s\.\-]+I[\s\.\-]+S\b', 'Jarvis', speech_text, flags=re.IGNORECASE)

    engine = pyttsx3.init('nsss')
    engine.setProperty('rate', 180)
    try:
        eel.DisplayMessage(text)
    except Exception:
        pass
    engine.say(speech_text)
    try:
        eel.receiverText(text)
    except Exception:
        pass
    engine.runAndWait()




@eel.expose
def takecommand():
    r = sr.Recognizer()
    with sr.Microphone() as source:
        print("Listening....")
        eel.DisplayMessage("Listening....")
        r.pause_threshold = 1
        r.adjust_for_ambient_noise(source)
        audio = r.listen(source, 10, 6)

    try:
        print('Recognizing....')
        eel.DisplayMessage("Recognizing....")
        query = r.recognize_google(audio, language='en-in')
        print(f"user said: {query}")
        eel.DisplayMessage(query)
        time.sleep(3)
    except Exception:
        return ""
    return query.lower()


@eel.expose
def allCommands(message=1):
    try:
        if message == 1:
            query = takecommand()
            if not query:
                if hasattr(eel, "ShowHood"):
                    eel.ShowHood()
                return
            try:
                eel.senderText(query)
            except Exception:
                pass
        else:
            query = str(message).strip()
            try:
                eel.senderText(query)
            except Exception:
                pass

        print(f"Query received: {query}")

        def status_callback(status_text):
            try:
                eel.DisplayMessage(status_text)
            except Exception:
                pass

        # Execute through Agentic Orchestrator (Fast Path or Agent Planner)
        from engine.agent.orchestrator import orchestrator
        response = orchestrator.execute(query, status_callback=status_callback)

        speak(response)

    except Exception as e:
        print("Error in allCommands():", e)
        speak("I encountered an issue processing your request, sir.")

    # Reset HUD state
    try:
        if hasattr(eel, "ShowHood"):
            eel.ShowHood()
    except Exception:
        pass
