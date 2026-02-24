import os
import time
import fitz
import docx
import pyttsx3
import speech_recognition as sr
import streamlit as st
from dotenv import load_dotenv
from groq import Groq


load_dotenv("mydata.env")
client = Groq(api_key=os.getenv("GROQ_API_KEY"))


st.set_page_config(page_title="AI Mock Interviewer", layout="centered")

st.markdown("""
<style>
    /* Dark Gradient Background */
    .stApp {
        background: linear-gradient(135deg, #0f172a 0%, #1e1b4b 100%);
        color: #f8fafc;
    }
    
    /* Glowing Title */
    h1 {
        color: #38bdf8;
        text-shadow: 0px 0px 15px rgba(56, 189, 248, 0.5);
        text-align: center;
        font-family: 'Trebuchet MS', sans-serif;
    }

    /* Modern Glassmorphism Cards */
    .card {
        background: rgba(30, 41, 59, 0.7);
        backdrop-filter: blur(10px);
        color: #f3f4f6;
        padding: 25px;
        border-radius: 15px;
        border: 1px solid rgba(56, 189, 248, 0.3);
        box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.8);
        margin-bottom: 25px;
        transition: transform 0.3s ease;
    }

    /* Custom Progress Bar */
    .stProgress > div > div > div > div {
        background-image: linear-gradient(to right, #0ea5e9 , #c084fc);
    }

    /* Pulse animation for 'Listening' */
    .listening-pulse {
        color: #f43f5e;
        font-weight: bold;
        animation: pulse-animation 2s infinite;
    }
    @keyframes pulse-animation {
        0% { opacity: 1; }
        50% { opacity: 0.4; }
        100% { opacity: 1; }
    }
</style>
""", unsafe_allow_html=True)


def speak(text):
    """Handles text-to-speech using default system voice."""
    engine = pyttsx3.init()
    
    engine.setProperty("rate", 145)
    engine.say(text)
    engine.runAndWait()
    engine.stop()

def listen_answer():
    r = sr.Recognizer()
    with sr.Microphone() as source:
        r.adjust_for_ambient_noise(source, duration=0.5)
        try:
            audio = r.listen(source, timeout=10, phrase_time_limit=15)
            text = r.recognize_google(audio)
            return text
        except Exception:
            return "ERROR"


def extract_resume(file):
    if file.name.endswith(".pdf"):
        doc = fitz.open(stream=file.read(), filetype="pdf")
        return "".join(p.get_text() for p in doc)
    d = docx.Document(file)
    return "\n".join(p.text for p in d.paragraphs)

def get_ai_response(prompt):
    res = client.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3
    )
    return res.choices[0].message.content.strip()


if "q_index" not in st.session_state:
    st.session_state.q_index = 0
    st.session_state.history = []
    st.session_state.questions = []
    st.session_state.active = False
    st.session_state.waiting_for_input = False

st.title("🎙️ AI Cyber-Interviewer")

if not st.session_state.active:
    st.markdown("<div class='card'><b>System Initialized.</b> Upload your resume and job description to begin the simulation.</div>", unsafe_allow_html=True)
    
    col1, col2 = st.columns(2)
    with col1:
        resume = st.file_uploader("📂 Upload Resume", type=["pdf", "docx"])
    with col2:
        job = st.text_area("🎯 Job Description", placeholder="Paste the role details here...")
    
    if st.button("🚀 Start Interview"):
        if resume and job:
            with st.status("Analyzing Resume...", expanded=True) as status:
                resume_text = extract_resume(resume)
                intro_q = get_ai_response(f"Based on this Resume: {resume_text[:1000]} and Job: {job[:500]}, ask ONE short introductory interview question (max 12 words).")
                base_qs = [
                    "What are your core technical strengths?",
                    "Can you describe a difficult project and how you handled it?",
                    "Why should we choose you over other candidates?",
                    "How do you stay updated with the latest industry trends?",
                    "Do you have any questions for the board?"
                ]
                st.session_state.questions = [intro_q] + base_qs
                st.session_state.active = True
                status.update(label="Ready!", state="complete", expanded=False)
            st.rerun()
        else:
            st.warning("Please provide all required inputs.")


if st.session_state.active and st.session_state.q_index < len(st.session_state.questions):
    total_qs = len(st.session_state.questions)
    current_idx = st.session_state.q_index
    current_q = st.session_state.questions[current_idx]

    st.progress((current_idx) / total_qs)
    st.write(f"Progress: {current_idx + 1} / {total_qs}")

    st.markdown(f"""
    <div class='card'>
        <span style='color: #38bdf8; font-size: 0.8em;'>INTERVIEWER QUESTION</span>
        <br><br>
        <b style='font-size: 1.2em;'>{current_q}</b>
    </div>
    """, unsafe_allow_html=True)
    
    if not st.session_state.waiting_for_input:
        with st.spinner("Bot is speaking..."):
            speak(current_q)
        st.session_state.waiting_for_input = True
        st.rerun()

    if st.session_state.waiting_for_input:
        st.markdown("<div class='listening-pulse'>🎤 LISTENING...</div>", unsafe_allow_html=True)
        user_speech = listen_answer()

        if user_speech not in ["TIMEOUT", "ERROR"]:
            st.success(f"Captured: {user_speech}")
            st.session_state.history.append({"q": current_q, "a": user_speech})
            st.session_state.q_index += 1
            st.session_state.waiting_for_input = False
            time.sleep(1.2) 
            st.rerun()
        else:
            if st.button("Retry Speaking"):
                st.rerun()


if st.session_state.active and st.session_state.q_index >= len(st.session_state.questions):
    st.balloons()
    st.markdown("<div class='card'><h2>Simulation Complete</h2></div>", unsafe_allow_html=True)
    
    full_transcript = "\n".join([f"Q: {i['q']}\nA: {i['a']}" for i in st.session_state.history])
    
    with st.spinner("Generating Performance Report..."):
        feedback = get_ai_response(f"Evaluate this interview transcript. Give a score /10, a Verdict (Hired/Not), and 3 bullet points for improvement:\n\n{full_transcript}")
    
    st.markdown("### 📊 Feedback Report")
    st.info(feedback)
    
    if st.button("Restart New Session"):
        st.session_state.active = False
        st.session_state.q_index = 0
        st.session_state.history = []
        st.rerun()