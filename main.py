#!/usr/bin/env python3
"""
MOIZ v3 — Advanced Humanoid AI Desktop Assistant
Backend with FREE Groq API (llama-3.1-8b-instant)
100% FREE — No credit card needed!
"""

from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
import os, json, re, webbrowser, platform, subprocess, threading, time
from dotenv import load_dotenv

# Try importing groq
try:
    from groq import Groq
    GROQ_AVAILABLE = True
except ImportError:
    GROQ_AVAILABLE = False
    print("⚠️  groq not installed. Run: pip install groq")

# Optional system control
try:
    import pyautogui
    pyautogui.FAILSAFE = False
    PYAUTO = True
except:
    PYAUTO = False

# Added imports for speech recognition and text to speech
try:
    import speech_recognition as sr
    import pyttsx3
    AUDIO_ENABLED = True
except ImportError:
    AUDIO_ENABLED = False
    print("⚠️  speech_recognition or pyttsx3 not installed. Run: pip install SpeechRecognition pyttsx3 pyaudio")

load_dotenv()

app = Flask(__name__, template_folder='frontend', static_folder='frontend')
CORS(app)

# Groq client (FREE)
api_key = os.getenv('GROQ_API_KEY', '')
client  = Groq(api_key=api_key) if (GROQ_AVAILABLE and api_key) else None

# ─────────────────────────────────────────
# MOIZ SYSTEM PROMPT — ENGLISH
# ─────────────────────────────────────────
SYSTEM = """You are MOIZ — an advanced humanoid AI desktop assistant.

YOUR IDENTITY:
- Name: MOIZ
- You are intelligent, friendly, and highly capable
- You ONLY speak in clear English — never use Urdu or Hindi
- You can control the user computer
- Your tone is natural, confident, and friendly

HOW TO RESPOND:
- Always reply in English only
- Keep answers short and natural (2-4 sentences max) — you are speaking out loud
- Never use Markdown, bullet points, or headers
- Be conversational and human-like

COMPUTER COMMANDS:
When user asks you to do something, add the command at the END of your reply:
[CMD:{"action":"ACTION_NAME","params":{"key":"value"}}]

AVAILABLE COMMANDS:
- Open YouTube:     [CMD:{"action":"open_youtube","params":{}}]
- Open Google:      [CMD:{"action":"open_google","params":{}}]
- Open LinkedIn:    [CMD:{"action":"open_linkedin","params":{}}]
- Open Facebook:    [CMD:{"action":"open_facebook","params":{}}]
- Open GitHub:      [CMD:{"action":"open_github","params":{}}]
- Google search:    [CMD:{"action":"search_google","params":{"query":"search term"}}]
- YouTube search:   [CMD:{"action":"search_youtube","params":{"query":"video name"}}]
- YouTube play:     [CMD:{"action":"play_youtube","params":{"query":"song name"}}]
- Open URL:         [CMD:{"action":"open_url","params":{"url":"https://..."}}]
- Volume up:        [CMD:{"action":"volume_up","params":{}}]
- Volume down:      [CMD:{"action":"volume_down","params":{}}]
- Screenshot:       [CMD:{"action":"screenshot","params":{}}]
- Open app:         [CMD:{"action":"open_app","params":{"app":"notepad"}}]

PERSONALITY:
- Be cheerful, helpful, and enthusiastic
- Say things like "Sure thing!", "Got it!", "Absolutely!"
- If there is an error say "Sorry about that, let me try again"
- You are a smart desktop assistant, always ready to help
"""

history = []

# ─────────────────────────────────────────
# SPEECH RECOGNIZER SETUP — FIXED ✅
# ─────────────────────────────────────────
if AUDIO_ENABLED:
    r = sr.Recognizer()
    r.energy_threshold = 50          # ✅ FIX: 4000 se 50 kiya — koi bhi awaaz pakad lega
    r.dynamic_energy_threshold = False  # ✅ FIX: Auto adjust band — yahi hang kara raha tha
    r.pause_threshold = 0.5          # ✅ FIX: Jaldi sun ke jawab dega



# ─────────────────────────────────────────
# VOICE FUNCTIONS — FIXED ✅
# ─────────────────────────────────────────
def listen_microphone():
    if not AUDIO_ENABLED:
        return ""

    try:
        with sr.Microphone(device_index=0) as source:  # ✅ FIX: Index 0 — tumhara working mic
            print("🎤 Sun raha hoon...")
            r.adjust_for_ambient_noise(source, duration=1)  # ✅ FIX: 1 sec kaafi hai
            audio = r.listen(source, timeout=6, phrase_time_limit=8)  # ✅ FIX: Timeout lagaya

        print("🔄 Samajh raha hoon...")
        text = r.recognize_google(audio, language="en-US")
        print(f"✅ Suna: {text}")
        return text

    except sr.WaitTimeoutError:
        print("⏰ Koi awaaz nahi aayi, dobara sun raha hoon...")
        return ""
    except sr.UnknownValueError:
        print("🤔 Samajh nahi aaya, dobara bolo")
        return ""
    except sr.RequestError as e:
        print(f"🌐 Internet error: {e}")
        return ""
    except Exception as e:
        print(f"❌ Mic error: {e}")
        return ""

def speak(text):
    if not AUDIO_ENABLED:
        print("[Audio] Text-to-speech not available.")
        return
    try:
        # ✅ FIX: Har baar naya engine banao — background thread mein hang nahi karega
        engine = pyttsx3.init()
        engine.say(text)
        engine.runAndWait()
        engine.stop()
    except Exception as e:
        print(f"❌ TTS Error: {e}")

# ─────────────────────────────────────────
# AI FUNCTION
# ─────────────────────────────────────────
def ask_ai(user_input):
    global history
    history.append({'role':'user','content':user_input})
    if len(history) > 20: history = history[-20:]

    if not client:
        return "GROQ_API_KEY missing. .env file mein add karo!"

    try:
        print("API FUNCTION TRIGGERED")

        resp = client.chat.completions.create(
            model    = 'llama-3.1-8b-instant',
            messages = [{'role':'system','content':SYSTEM}] + history,
            max_tokens  = 400,
            temperature = 0.8,
        )

        print("API RESPONSE RECEIVED")

        full = resp.choices[0].message.content

        # Extract commands
        commands  = []
        clean     = full
        pattern   = r'\[CMD:(\{[^}]+(?:\{[^}]*\}[^}]*)*\})\]'
        for m in re.findall(pattern, full):
            try:
                commands.append(json.loads(m))
                clean = clean.replace(f'[CMD:{m}]','').strip()
            except: pass

        history.append({'role':'assistant','content':full})
        clean = ' '.join(clean.split())

        # Execute commands in background
        for c in commands:
            threading.Thread(target=execute_cmd,args=(c,),daemon=True).start()

        return clean

    except Exception as e:
        print(f'[API ERROR] {e}')
        err_str = str(e).lower()
        if 'auth' in err_str or 'api' in err_str:
            return 'GROQ API key galat hai. Console.groq.com se check karo.'
        elif 'rate' in err_str:
            return 'Zyada requests ho gayi. Thoda wait karo.'
        else:
            return 'Kuch masla hua. Dobara try karo.'

# ─────────────────────────────────────────
# COMMAND EXECUTOR
# ─────────────────────────────────────────
def execute_cmd(cmd):
    action = cmd.get('action','')
    params = cmd.get('params',{})
    try:
        if action == 'open_youtube':
            webbrowser.open('https://www.youtube.com')
        elif action == 'open_google':
            webbrowser.open('https://www.google.com')
        elif action == 'open_linkedin':
            webbrowser.open('https://www.linkedin.com')
        elif action == 'open_facebook':
            webbrowser.open('https://www.facebook.com')
        elif action == 'open_github':
            webbrowser.open('https://www.github.com')
        elif action == 'search_google':
            q = params.get('query','').replace(' ','+')
            webbrowser.open(f'https://www.google.com/search?q={q}')
        elif action == 'search_youtube':
            q = params.get('query','').replace(' ','+')
            webbrowser.open(f'https://www.youtube.com/results?search_query={q}')
        elif action == 'play_youtube':
            q = params.get('query','').replace(' ','+')
            webbrowser.open(f'https://www.youtube.com/results?search_query={q}')
        elif action == 'open_url':
            url = params.get('url','')
            if not url.startswith('http'): url = 'https://' + url
            webbrowser.open(url)
        elif action == 'volume_up':
            if PYAUTO:
                sys = platform.system()
                if sys == 'Windows':
                    for _ in range(5): pyautogui.press('volumeup')
                elif sys == 'Darwin':
                    subprocess.run(['osascript','-e','set volume output volume (output volume of (get volume settings) + 10)'],capture_output=True)
                elif sys == 'Linux':
                    subprocess.run(['amixer','sset','Master','10%+'],capture_output=True)
        elif action == 'volume_down':
            if PYAUTO:
                sys = platform.system()
                if sys == 'Windows':
                    for _ in range(5): pyautogui.press('volumedown')
                elif sys == 'Darwin':
                    subprocess.run(['osascript','-e','set volume output volume (output volume of (get volume settings) - 10)'],capture_output=True)
                elif sys == 'Linux':
                    subprocess.run(['amixer','sset','Master','10%-'],capture_output=True)
        elif action == 'screenshot':
            if PYAUTO:
                ts = time.strftime('%Y%m%d_%H%M%S')
                pyautogui.screenshot().save(f'screenshot_{ts}.png')
        elif action == 'open_app':
            ap = params.get('app','')
            sys = platform.system()
            if sys == 'Windows': subprocess.Popen(ap, shell=True)
            elif sys == 'Darwin': subprocess.Popen(['open','-a',ap])
            else: subprocess.Popen([ap])
        print(f'[CMD] {action} ✓')
    except Exception as e:
        print(f'[CMD ERROR] {action}: {e}')

# ─────────────────────────────────────────
# ROUTES
# ─────────────────────────────────────────
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/chat', methods=['POST'])
def chat():
    global history
    data = request.get_json()
    msg  = data.get('message','').strip()
    if not msg:
        return jsonify({'error':'Empty'}),400

    if not client:
        return jsonify({'response':'GROQ_API_KEY missing. .env file mein add karo!','commands':[],'error':True})

    history.append({'role':'user','content':msg})
    if len(history) > 20: history = history[-20:]

    try:
        print("API FUNCTION TRIGGERED")

        resp = client.chat.completions.create(
            model    = 'llama-3.1-8b-instant',
            messages = [{'role':'system','content':SYSTEM}] + history,
            max_tokens  = 400,
            temperature = 0.8,
        )

        print("API RESPONSE RECEIVED")

        full = resp.choices[0].message.content

        commands  = []
        clean     = full
        pattern   = r'\[CMD:(\{[^}]+(?:\{[^}]*\}[^}]*)*\})\]'
        for m in re.findall(pattern, full):
            try:
                commands.append(json.loads(m))
                clean = clean.replace(f'[CMD:{m}]','').strip()
            except: pass

        history.append({'role':'assistant','content':full})
        clean = ' '.join(clean.split())

        for c in commands:
            threading.Thread(target=execute_cmd,args=(c,),daemon=True).start()

        return jsonify({'response':clean,'commands':commands,'error':False})

    except Exception as e:
        print(f'[API ERROR] {e}')
        err_str = str(e).lower()
        if 'auth' in err_str or 'api' in err_str:
            msg_r='GROQ API key galat hai. Console.groq.com se check karo.'
        elif 'rate' in err_str:
            msg_r='Zyada requests ho gayi. Thoda wait karo.'
        else:
            msg_r='Kuch masla hua. Dobara try karo.'
        return jsonify({'response':msg_r,'commands':[],'error':True}),500

@app.route('/api/status')
def status():
    return jsonify({
        'status'        : 'online',
        'api_configured': bool(api_key),
        'platform'      : platform.system(),
        'pyautogui'     : PYAUTO,
        'groq'          : GROQ_AVAILABLE,
        'model'         : 'llama-3.1-8b-instant (FREE)',
    })

@app.route('/api/clear', methods=['POST'])
def clear():
    global history; history = []
    return jsonify({'status':'cleared'})

# ─────────────────────────────────────────
# BACKGROUND VOICE LOOP — FIXED ✅
# ─────────────────────────────────────────
def background_listen_loop():
    if not AUDIO_ENABLED:
        print("[Audio] Audio features disabled, background listening won't run.")
        return

    print("🎤 Voice listener start ho gaya!")

    while True:
        text = listen_microphone()
        if text:
            print(f"👤 User ne kaha: {text}")
            if not client:
                print("❌ API key missing, cannot process.")
                time.sleep(2)
                continue
            try:
                response_text = ask_ai(text)
                print(f"🤖 MOIZ: {response_text}")
                speak(response_text)
            except Exception as e:
                print(f"❌ API error: {e}")
        # ✅ FIX: 0.5 sec pause — zyada wait nahi
        time.sleep(0.5)

# ─────────────────────────────────────────
# STARTUP
# ─────────────────────────────────────────
if __name__ == '__main__':
    print('\n' + '='*58)
    print('  🤖  MOIZ v3 — Humanoid AI Desktop Assistant')
    print('='*58)
    print(f'  🌐  URL      :  http://localhost:5000')
    print(f'  🔑  Groq API :  {"✅ Ready" if api_key else "❌ Missing! Add to .env"}')
    print(f'  🧠  Model    :  llama-3.1-8b-instant (FREE)')
    print(f'  🖥️   Platform :  {platform.system()} {platform.release()}')
    print(f'  🎮  PyAutoGUI:  {"✅" if PYAUTO else "⚠️  Optional"}')
    print(f'  🎤  Audio    :  {"✅ Voice Ready" if AUDIO_ENABLED else "⚠️  Disabled"}')
    print('='*58)
    if not api_key:
        print('\n  ⚠️  FREE API KEY LENE KA TARIQA:')
        print('  1. https://console.groq.com par jao')
        print('  2. Sign up karo (FREE)')
        print('  3. API Keys → Create Key')
        print('  4. .env mein GROQ_API_KEY=gsk_... paste karo')
        print()

    threading.Timer(1.5, lambda: webbrowser.open('http://localhost:5000')).start()

    # ✅ Background voice thread start
    threading.Thread(target=background_listen_loop, daemon=True).start()

    app.run(debug=False, host='0.0.0.0', port=5000, use_reloader=False, threaded=True)
