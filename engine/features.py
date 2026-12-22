from datetime import datetime
import re
from shlex import quote
import struct
import subprocess
import pyaudio
import pyautogui
import pygame
import eel
import os
import sqlite3
import webbrowser
import time
import requests

from engine.config import ASSISTANT_NAME, PICOVOICE_ACCESS_KEY, GROQ_API_KEY, GROQ_MODEL
ACCESS_KEY = PICOVOICE_ACCESS_KEY
from engine.command import *
import pywhatkit as kit
import pvporcupine
from groq import Groq
from engine.helper import extract_yt_term, remove_words

con = sqlite3.connect("jarvis.db")
cursor = con.cursor()

@eel.expose
def playAssistantSound():
    music_dir = "www/assets/audio/sound.wav"
    pygame.mixer.init()
    pygame.mixer.music.load(music_dir)
    pygame.mixer.music.play()

@eel.expose
def openCommand(query):
    query = query.replace(ASSISTANT_NAME, "").replace("open", "").strip()
    app_name = query

    if not app_name:
        speak("Please say an app or website to open")
        return

    try:
        cursor.execute('SELECT path FROM sys_commands WHERE name = ?', (app_name,))
        results = cursor.fetchall()

        if results:
            path = results[0][0]
            speak(f"Opening {app_name}")
            os.system(f"open '{path}'")
            return

        cursor.execute('SELECT url FROM web_commands WHERE name = ?', (app_name,))
        results = cursor.fetchall()

        if results:
            url = results[0][0]
            speak(f"Opening {app_name}")
            webbrowser.open(url)
            return

        speak(f"Opening {app_name}")
        os.system(f"open -a '{app_name}'")

    except Exception as e:
        print("❌ Error:", e)
        speak("Something went wrong while trying to open it.")

# Play YouTube
def PlayYouTube(query):
    search_term = extract_yt_term(query)
    speak("Playing " + search_term + " on YouTube")
    kit.playonyt(search_term)

# Hotword Detection

def hotword():
    keyword_list = ["jarvis", "alexa"]

    # 1. Try Picovoice Porcupine if access key is provided and valid
    if ACCESS_KEY:
        porcupine = None
        paud = None
        audio_stream = None
        try:
            porcupine = pvporcupine.create(
                access_key=ACCESS_KEY,
                keywords=keyword_list
            )

            paud = pyaudio.PyAudio()
            audio_stream = paud.open(
                rate=porcupine.sample_rate,
                channels=1,
                format=pyaudio.paInt16,
                input=True,
                frames_per_buffer=porcupine.frame_length
            )

            print("🎤 Listening for hotword (Porcupine)...")

            while True:
                keyword = audio_stream.read(porcupine.frame_length, exception_on_overflow=False)
                keyword = struct.unpack_from("h" * porcupine.frame_length, keyword)
                keyword_index = porcupine.process(keyword)

                if keyword_index >= 0:
                    detected_word = keyword_list[keyword_index]
                    print(f"✅ Hotword Detected: {detected_word}")
                    pyautogui.hotkey("command", "j")
                    time.sleep(2)

            return
        except Exception as e:
            print("⚠️ Picovoice Porcupine failed, switching to Google Speech Recognition listener:", e)
        finally:
            if porcupine:
                porcupine.delete()
            if audio_stream:
                audio_stream.close()
            if paud:
                paud.terminate()

    # 2. Fallback: Google Speech Recognition listener (no API key required)
    import speech_recognition as sr
    r = sr.Recognizer()
    print("🎤 Listening for hotword ('jarvis')... (No API Key Required)")

    try:
        with sr.Microphone() as source:
            r.adjust_for_ambient_noise(source, duration=1)
            while True:
                try:
                    audio = r.listen(source, phrase_time_limit=3)
                    text = r.recognize_google(audio).lower()
                    if "jarvis" in text or "alexa" in text:
                        print(f"✅ Hotword Detected: {text}")
                        pyautogui.hotkey("command", "j")
                        time.sleep(2)
                except sr.UnknownValueError:
                    pass
                except sr.RequestError:
                    time.sleep(2)
                except Exception:
                    time.sleep(1)
    except Exception as e:
        print("❌ Error in fallback hotword listener:", e)

@eel.expose
def findContact(query):
    words_to_remove = [ASSISTANT_NAME, 'make', 'a', 'to', 'phone', 'call', 'send', 'message', 'whatsapp', 'video']
    query = remove_words(query, words_to_remove).strip().lower()

    try:
        # Try exact match first
        cursor.execute("SELECT mobile_no FROM contacts_1 WHERE LOWER(name) = ?", (query,))
        result = cursor.fetchone()

        # Fallback to startswith match if exact fails
        if not result:
            cursor.execute("SELECT mobile_no FROM contacts_1 WHERE LOWER(name) LIKE ?", (query + '%',))
            result = cursor.fetchone()

        # Final fallback to anywhere match
        if not result:
            cursor.execute("SELECT mobile_no FROM contacts_1 WHERE LOWER(name) LIKE ?", ('%' + query + '%',))
            result = cursor.fetchone()

        if result:
            mobile_number_str = str(result[0])
            if not mobile_number_str.startswith('+91'):
                mobile_number_str = '+91' + mobile_number_str
            return mobile_number_str, query
        else:
            speak("Contact not found.")
            return None, None
    except Exception as e:
        speak("Something went wrong while finding the contact.")
        print("❌ Error in findContact:", e)
        return None, None

@eel.expose

# Corrected function signature
# This should go inside your features.py file

def sendMessageViaWeb(phone_number, message):
    import webbrowser
    import time
    import pyautogui

    try:
        # Removed the quote() function completely
        url = f"https://web.whatsapp.com/send?phone={phone_number}&text={message}"
        print(f"Opening WhatsApp Web: {url}")

        webbrowser.open(url)
        print("Waiting 20 seconds for page load...")
        time.sleep(10) 

        print("Pressing enter...")
        pyautogui.press("enter")
        
        time.sleep(2) 
        print("Message execution completed")

    except Exception as e:
        print("❌ ERROR:", e)

client = Groq(api_key=GROQ_API_KEY) if GROQ_API_KEY else None



def getGPTResponse(prompt):
    prompt_lower = prompt.lower()

    if any(x in prompt_lower for x in [
        "who created you",
        "who made you",
        "who is your creator",
        "who built you"
    ]):
        return "I was created by Bharath Kumar Reddy"

    if any(x in prompt_lower for x in [
        "who is your boss",
        "who is your master",
        "who controls you",
        "who is your owner"
    ]):
        return "Bharath Kumar Reddy is my boss."

    if not client:
        return "Please set your GROQ_API_KEY in the .env file."

    try:
        completion = client.chat.completions.create(
            model=GROQ_MODEL or "qwen/qwen3.8-27b",
            messages=[
                {
                    "role": "system",
                    "content": (
                         "You are Jarvis, an AI assistant. "
                         "Give very short, direct answers. "
                         "No explanations unless explicitly asked. "
                         "Maximum 4 sentence."
                         "If asked who created you, always reply: 'I was created by Bharath.'"
                         "If asked who is your boss, always reply: 'I was created by Bharath.'"
                    )
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            temperature=0.4,
            max_tokens=500
        )

        return completion.choices[0].message.content

    except Exception as e:
        print("❌ Groq API Error:", e)
        return "Sorry, I couldn't generate a response."



def getTime():
    now = datetime.now()
    current_time = now.strftime("%I:%M %p")
    text = f"The current time is {current_time}"
    speak(text)
    return text



