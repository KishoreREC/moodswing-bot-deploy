import streamlit as st
import base64, time, random, pyttsx3, threading
import speech_recognition as sr
import sounddevice as sd
import numpy as np
import wave, tempfile, os, requests
from dotenv import load_dotenv

# ─────────────────────────────────────────────
# 1️⃣  Setup
# ─────────────────────────────────────────────
load_dotenv()
st.set_page_config(
    page_title="Period Comfort Companion",
    layout="wide",
    page_icon="🌸"
)

# Text-to-speech init
def init_tts():
    try:
        engine = pyttsx3.init()
        voices = engine.getProperty("voices")
        for v in voices:
            if "female" in v.name.lower() or "zira" in v.name.lower():
                engine.setProperty("voice", v.id)
                break
        engine.setProperty("rate", 150)
        engine.setProperty("volume", 0.8)
        return engine
    except:
        st.warning("Text-to-speech not available.")
        return None

tts_engine = init_tts()

# ─────────────────────────────────────────────
# 2️⃣  Global Styles (responsive)
# ─────────────────────────────────────────────
st.markdown("""
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
html, body, [class*="css"]  {
    font-family: 'Segoe UI', sans-serif;
    margin: 0;
    padding: 0;
}
.main {
    background: linear-gradient(135deg,#0f2027 0%,#203a43 50%,#2c5364 100%);
    color: #f0f0f0;
}
.stChatInput {
    position: fixed;
    bottom: 110px;
    width: 90%;
    left: 5%;
    background: #1e1e1e;
    border-radius: 20px;
    border: 2px solid #444;
    color: #f0f0f0;
}
.voice-container {
    position: fixed;
    bottom: 20px;
    width: 100%;
    text-align: center;
    padding: 10px 0;
}
.chat-container {
    padding: 0 5% 220px 5%;
    margin-bottom: 100px;
}
.stButton button {
    background: linear-gradient(45deg,#26a69a,#7e57c2);
    color: #fff;
    border: none;
    border-radius: 20px;
    padding: 8px 18px;
    margin: 6px 0;
    font-size: 1rem;
}
.stButton button:hover {
    background: linear-gradient(45deg,#2bbbad,#9575cd);
}
[data-testid="stSidebar"] {
    background: #121212;
    color: #f0f0f0;
}
.disclaimer {
    background: #1e1e1e;
    border: 1px solid #555;
    border-radius: 6px;
    padding: 8px;
    margin-top: 8px;
    font-size: 0.85rem;
    color: #ddd;
    line-height: 1.3;
}
@media (max-width: 768px){
    .stChatInput { width: 96%; left: 2%; }
    .chat-container { padding: 0 2% 220px 2%; }
}
</style>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────
# 3️⃣  State
# ─────────────────────────────────────────────
if "conversation_history" not in st.session_state:
    st.session_state.conversation_history = [
        {"role": "assistant",
         "content": "🌸 Hi lovely! I'm here to support you through this time. How are you feeling right now?"}
    ]
if "last_response_time" not in st.session_state:
    st.session_state.last_response_time = time.time()

# ─────────────────────────────────────────────
# 4️⃣  Helper Data
# ─────────────────────────────────────────────
PERIOD_PAIN_GUIDES = {
    "instant_relief": [
        "🔥 Apply a heating pad to lower abdomen 15–20 min",
        "💆‍♀️ Gentle circular massage",
        "🫖 Warm herbal tea (chamomile/ginger)",
        "🚶‍♀️ Light walk to improve circulation",
        "🌬️ Deep breathing: inhale 4, hold 4, exhale 6"
    ],
    "diet_nutrition": [
        "🍌 Potassium foods: bananas, avocados",
        "🐟 Omega-3: salmon, walnuts, flaxseeds",
        "🥬 Magnesium foods: greens, nuts, dark chocolate",
        "💧 Stay hydrated",
        "❌ Reduce salt, sugar, caffeine",
        "🍍 Pineapple for bromelain (anti-inflammatory)"
    ],
    "exercise_yoga": [
        "🧘‍♀️ Child's pose",
        "🐈 Cat–cow stretch",
        "🦋 Butterfly pose",
        "🚶‍♀️ Light walk/swim",
        "💃 Gentle restorative yoga"
    ],
    "natural_remedies": [
        "🌿 Ginger tea",
        "🌸 Cinnamon tea",
        "💊 Magnesium supplement (doctor first)",
        "🛁 Warm bath with Epsom salts",
        "✨ Lavender or clary sage oil massage"
    ],
    "medical_options": [
        "💊 OTC pain relievers (ibuprofen/naproxen)",
        "📅 Hormonal birth control (doctor)",
        "🌡️ Track cycle",
        "🏥 Doctor if pain is severe",
        "📋 Prescription options with provider"
    ],
    "emotional_care": [
        "📔 Journal your feelings",
        "🎧 Calming music / meditation",
        "🛌 Extra rest",
        "💝 Self-compassion",
        "📞 Call a supportive friend"
    ]
}

COMFORTING_MESSAGES = [
    "You're doing amazing, even if it doesn’t feel like it 🌸",
    "Your feelings are valid and important 💖",
    "This is temporary, and you’re strong enough to get through it 🌺",
    "Be gentle with yourself today – you deserve kindness 🌷",
    "Your body is doing incredible things, even when it feels tough 🌼"
]

DISCLAIMERS = {
    "food": "⚠️ **Food Note:** Check allergies and consult a healthcare provider if needed.",
    "supplements": "⚠️ **Supplement Note:** Consult a healthcare provider before new supplements.",
    "medical": "⚠️ **Medical Note:** I’m an AI companion, not a medical professional.",
    "exercise": "⚠️ **Exercise Note:** Stop any activity causing pain; consult a doctor if unsure.",
    "general": "⚠️ **General Note:** Everyone’s body is different; results vary."
}

def add_disclaimer(msg, kind="general"):
    return f"{msg}\n\n<div class='disclaimer'>{DISCLAIMERS.get(kind, DISCLAIMERS['general'])}</div>"

# ─────────────────────────────────────────────
# 5️⃣  Functions
# ─────────────────────────────────────────────
def speak_text(text):
    if not tts_engine:
        return
    def _s():
        clean = text.replace("<div", "").split("⚠️")[0]
        tts_engine.say(clean)
        tts_engine.runAndWait()
    threading.Thread(target=_s).start()

def record_audio(duration=5, rate=16000):
    try:
        st.info("🎤 Recording…")
        data = sd.rec(int(duration * rate), samplerate=rate,
                      channels=1, dtype="int16")
        sd.wait()
        with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp:
            with wave.open(tmp.name, "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(rate)
                wf.writeframes(data.tobytes())
            return tmp.name
    except Exception as e:
        st.error(f"Recording failed: {e}")
        return None

def transcribe_audio(path):
    r = sr.Recognizer()
    try:
        with sr.AudioFile(path) as src:
            audio = r.record(src)
        return r.recognize_google(audio)
    except sr.UnknownValueError:
        st.error("Could not understand the audio.")
    except Exception as e:
        st.error(f"Speech error: {e}")

def suggest_craving_food():
    craving = random.choice(["dark chocolate", "warm soup", "fresh fruit"])
    return add_disclaimer(f"🌸 How about some {craving}? 🍫", "food")

def get_fallback_response(text):
    t = text.lower()
    if any(w in t for w in ["pain","cramp","ache"]):
        return "🌸 Try a heating pad, gentle massage, and deep breathing. 💖"
    if any(w in t for w in ["sad","mood","depress"]):
        return "🌺 Your feelings are valid. Would you like self-care ideas? 💝"
    if any(w in t for w in ["tired","sleep"]):
        return "😴 Normal to feel tired. Rest and maybe a warm bath 🛁"
    if any(w in t for w in ["food","chocolate","craving"]):
        return suggest_craving_food()
    if any(w in t for w in ["hello","hi","hey"]):
        return "🌸 Hello lovely! How are you feeling today? 💖"
    return random.choice(COMFORTING_MESSAGES)

def generate_response(user_input):
    st.session_state.conversation_history.append({"role":"user","content":user_input})
    context = ("You are a comforting chatbot supporting someone experiencing period symptoms. "
               "Be validating, gentle, and practical. Always remind you’re not a medical professional.")
    try:
        key = os.getenv("GROQ_API_KEY")
        if not key:
            return get_fallback_response(user_input)
        recent = st.session_state.conversation_history[-6:]
        resp = requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            json={
                "model": "llama3-8b-8192",
                "messages": [{"role": "system", "content": context}] + recent,
                "temperature": 0.7,
                "max_tokens": 500
            },
            timeout=30
        )
        if resp.status_code == 200:
            ans = resp.json()["choices"][0]["message"]["content"]
            if any(k in ans.lower() for k in ["eat","food","tea","chocolate"]):
                ans = add_disclaimer(ans,"food")
            elif any(k in ans.lower() for k in ["exercise","yoga","stretch"]):
                ans = add_disclaimer(ans,"exercise")
            elif any(k in ans.lower() for k in ["doctor","medical","pill","ibuprofen"]):
                ans = add_disclaimer(ans,"medical")
            st.session_state.conversation_history.append({"role":"assistant","content":ans})
            st.session_state.last_response_time = time.time()
            return ans
        else:
            return get_fallback_response(user_input)
    except Exception:
        return get_fallback_response(user_input)

def get_guide(kind):
    g = {
        "instant": "\n".join(PERIOD_PAIN_GUIDES["instant_relief"]),
        "diet": "\n".join(PERIOD_PAIN_GUIDES["diet_nutrition"]),
        "exercise": "\n".join(PERIOD_PAIN_GUIDES["exercise_yoga"]),
        "natural": "\n".join(PERIOD_PAIN_GUIDES["natural_remedies"]),
        "medical": "\n".join(PERIOD_PAIN_GUIDES["medical_options"]),
        "emotional": "\n".join(PERIOD_PAIN_GUIDES["emotional_care"])
    }
    guide = g.get(kind, "Support not found.")
    tag = "food" if kind in ["diet","natural"] else kind if kind in ["exercise","medical"] else "general"
    return add_disclaimer(guide, tag)

# ─────────────────────────────────────────────
# 6️⃣  UI Layout
# ─────────────────────────────────────────────
c1, c2, c3 = st.columns([1,3,1])
with c2:
    st.title("🌸 Period Comfort Companion")
    st.caption("Your gentle space for support during this time")

# Sidebar
with st.sidebar:
    st.header("💖 Comfort Tools")
    if st.button("🔥 Instant Relief"): st.session_state.conversation_history.append({"role":"assistant","content":get_guide("instant")})
    if st.button("🍎 Nutrition Guide"): st.session_state.conversation_history.append({"role":"assistant","content":get_guide("diet")})
    if st.button("🧘 Exercise & Yoga"): st.session_state.conversation_history.append({"role":"assistant","content":get_guide("exercise")})
    if st.button("🌿 Natural Remedies"): st.session_state.conversation_history.append({"role":"assistant","content":get_guide("natural")})
    if st.button("💊 Medical Options"): st.session_state.conversation_history.append({"role":"assistant","content":get_guide("medical")})
    if st.button("❤️ Emotional Care"): st.session_state.conversation_history.append({"role":"assistant","content":get_guide("emotional")})
    if tts_engine:
        v = st.slider("Voice Volume", 0.0, 1.0, 0.8, 0.1); tts_engine.setProperty("volume", v)
        r = st.slider("Voice Speed", 100, 200, 150, 10);  tts_engine.setProperty("rate", r)
    if st.button("🗑️ Clear Conversation"):
        st.session_state.conversation_history=[{"role":"assistant","content":"🌸 Hi lovely! I'm here to support you."}]
        st.rerun()
    st.info("I’m an AI companion, not a medical professional. 🌷")

# Chat display
st.markdown('<div class="chat-container">', unsafe_allow_html=True)
for i, m in enumerate(st.session_state.conversation_history):
    if m["role"] == "user":
        with st.chat_message("user", avatar="👩"):
            st.markdown(m["content"])
    else:
        with st.chat_message("assistant", avatar="🌸"):
            st.markdown(m["content"], unsafe_allow_html=True)
            if st.button("🔊", key=f"sp{i}", help="Play voice"):
                speak_text(m["content"])
st.markdown('</div>', unsafe_allow_html=True)

# Voice input
st.markdown('<div class="voice-container">', unsafe_allow_html=True)
if st.button("🎤 Record Voice (5s)"):
    with st.spinner("Recording…"):
        path = record_audio()
        if path:
            txt = transcribe_audio(path)
            os.unlink(path)
            if txt:
                st.session_state.conversation_history.append({"role":"user","content":txt})
                st.session_state.conversation_history.append({"role":"assistant","content":generate_response(txt)})
st.markdown('</div>', unsafe_allow_html=True)

# Text input
user_msg = st.chat_input("Share how you're feeling today…")
if user_msg:
    st.session_state.conversation_history.append({"role":"user","content":user_msg})
    st.session_state.conversation_history.append({"role":"assistant","content":generate_response(user_msg)})

# Gentle idle nudge
if time.time() - st.session_state.last_response_time > 300:
    msg = random.choice(COMFORTING_MESSAGES)
    st.session_state.conversation_history.append({"role":"assistant","content":msg})
    st.session_state.last_response_time = time.time()
