# =================================================
# IMPORTS
# =================================================
import streamlit as st
import base64
import pickle
import re
import cv2
import time
from deepface import DeepFace
import speech_recognition as sr
import pandas as pd
import mysql.connector
from datetime import datetime

# =================================================
# PAGE CONFIG
# =================================================
st.set_page_config(
    page_title="AMDOX Emotion Intelligence",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# =================================================
# SESSION STATE
# =================================================
st.session_state.setdefault("started", False)
st.session_state.setdefault("logged_in", False)
st.session_state.setdefault("emotion", None)
st.session_state.setdefault("auto_triggered", False)
st.session_state.setdefault("last_mode", None)

# =================================================
# LOGO UTILS
# =================================================
def get_base64_image(path):
    try:
        with open(path, "rb") as f:
            return base64.b64encode(f.read()).decode()
    except:
        return None

logo_base64 = get_base64_image("amdox.png")

# =================================================
# GLOBAL CSS (NEW UI – SAFE)
# =================================================
st.markdown("""
<style>
header {visibility: hidden;}

[data-testid="stAppViewContainer"] {
    background:
        linear-gradient(rgba(255,255,255,0.85), rgba(255,255,255,0.85)),
        url("https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcQ7Nmr0DUALwBscRwZdVaQHew5-cwDBY7W_MQ&s")
        no-repeat center fixed;
    background-size: cover;
    min-height: 100vh;
}

.block-container {
    max-width: 1100px;
    padding-top: 10px !important;
}

/* LOGO */
.fixed-logo {
    position: fixed;
    top: 14px;
    left: 24px;
    z-index: 9999;
    width: 170px;
    height: 80px;
    background: rgba(255,255,255,0.75);
    border-radius: 14px;
    padding: 10px;
    box-shadow: 0 4px 14px rgba(0,0,0,0.18);
    display: flex;
    align-items: center;
    justify-content: center;
}

/* HERO */
.hero {
    height: 100vh;
    display: flex;
    align-items: center;
    justify-content: center;
}

.hero-content {
    text-align: center;
}

.hero h1 {
    font-size: 76px;
    font-weight: 800;
}

.hero p {
    font-size: 24px;
}

.hero-btn {
    background: linear-gradient(90deg,#ff7a18,#ff0066);
    color: white;
    border-radius: 30px;
    padding: 14px 50px;
    font-size: 18px;
    border: none;
    cursor: pointer;
}

/* AUTH UI */
.auth-wrapper {
    display: flex;
    justify-content: center;
    margin-top: 40px;
}

.auth-card {
    width: 340px;
}

.stTabs [role="tablist"] {
    justify-content: center;
}
</style>
""", unsafe_allow_html=True)

# =================================================
# LOGO
# =================================================
if logo_base64:
    st.markdown(f"""
    <div class="fixed-logo">
        <img src="data:image/png;base64,{logo_base64}">
    </div>
    """, unsafe_allow_html=True)

# =================================================
# LANDING PAGE
# =================================================
if not st.session_state.started:
    st.markdown("""
    <form>
        <div class="hero">
            <div class="hero-content">
                <h1>Hello!</h1>
                <p>
                    Welcome to <b>AMDOX Emotion Intelligence System</b><br>
                    AI-powered emotion monitoring to prevent employee burnout.
                </p>
                <button class="hero-btn" name="start" value="true"> Let’s Go</button>
            </div>
        </div>
    </form>
    """, unsafe_allow_html=True)

    if st.query_params.get("start"):
        st.session_state.started = True
        st.query_params.clear()
        st.rerun()

    st.stop()

# =================================================
# MYSQL (UNCHANGED – WORKING)
# =================================================
def get_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="dibyangna21@",
        database="amdocs_ai"
    )

# =================================================
# LOAD MODELS
# =================================================
model = pickle.load(open("models/text_emotion_model.pkl", "rb"))
vectorizer = pickle.load(open("models/tfidf.pkl", "rb"))

# =================================================
# TEXT CLEANING
# =================================================
def clean_text(text):
    text = str(text).lower()
    text = re.sub(r"http\S+", "", text)
    text = re.sub(r"[^a-z\s]", "", text)
    return re.sub(r"\s+", " ", text).strip()

# =================================================
# EMOTION LOGIC
# =================================================
def normalize_emotion(e):
    if e in ["angry", "fear", "sad", "stress"]:
        return "stress"
    elif e in ["happy", "surprise"]:
        return "happy"
    return "neutral"

def text_emotion(text):
    vec = vectorizer.transform([clean_text(text)])
    return normalize_emotion(model.predict(vec)[0])

def voice_emotion():
    r = sr.Recognizer()
    with sr.Microphone() as source:
        st.info("Speak now...")
        audio = r.listen(source)
    try:
        text = r.recognize_google(audio)
        st.success(f"You said: {text}")
        return text_emotion(text)
    except:
        st.error("Could not understand audio")
        return "neutral"

def camera_emotion():
    cap = cv2.VideoCapture(0)
    frame_box = st.empty()
    detected = "neutral"
    start = time.time()

    while time.time() - start < 6:
        ret, frame = cap.read()
        if not ret:
            break
        try:
            result = DeepFace.analyze(frame, actions=["emotion"], enforce_detection=False)
            detected = normalize_emotion(result[0]["dominant_emotion"])
        except:
            pass
        frame_box.image(frame, channels="BGR")

    cap.release()
    frame_box.empty()
    return detected

# =================================================
# TASK RECOMMENDATION
# =================================================
def recommend_tasks(emotion):
    if emotion == "happy":
        return ["Creative tasks", "Client interaction", "Presentations", "Brainstorming"]
    elif emotion == "neutral":
        return ["Routine office work", "Documentation", "Reporting", "Meetings"]
    else:
        return ["Low workload tasks", "Take breaks", "Wellness activities"]

# =================================================
# DATABASE FUNCTIONS (SAFE – OLD WORKING)
# =================================================
def register_user(username, password, role):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO users (username,password,role) VALUES (%s,%s,%s)",
        (username, password, role)
    )
    conn.commit()
    conn.close()

def authenticate(username, password):
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    cur.execute(
        "SELECT role FROM users WHERE username=%s AND password=%s",
        (username, password)
    )
    user = cur.fetchone()
    conn.close()
    return user["role"] if user else None

def log_emotion(employee, emotion):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO emotion_logs (employee,emotion,timestamp) VALUES (%s,%s,%s)",
        (employee, emotion, datetime.now())
    )
    conn.commit()
    conn.close()

def fetch_emotions():
    conn = get_connection()
    df = pd.read_sql("SELECT * FROM emotion_logs", conn)
    conn.close()
    return df

def detect_stress(employee):
    df = fetch_emotions()
    recent = df[df.employee == employee].tail(5)
    return (recent.emotion == "stress").sum() >= 3

def detect_burnout(employee):
    df = fetch_emotions()
    emp = df[df.employee == employee]
    return len(emp) >= 5 and (emp.emotion == "stress").mean() >= 0.7
def get_burnout_employees():
    df = fetch_emotions()
    burnout_list = []

    for emp in df["employee"].unique():
        emp_df = df[df.employee == emp]

        if len(emp_df) >= 5:
            stress_ratio = (emp_df.emotion == "stress").mean()

            if stress_ratio >= 0.7:
                burnout_list.append({
                    "Employee": emp,
                    "Total Records": len(emp_df),
                    "Stress %": round(stress_ratio * 100, 2)
                })

    return pd.DataFrame(burnout_list)

# =================================================
# LOGIN / REGISTER
# =================================================
if not st.session_state.logged_in:
    st.markdown('<div class="auth-wrapper"><div class="auth-card">', unsafe_allow_html=True)

    login, register = st.tabs(["Login", "Register"])

    with login:
        u = st.text_input("Username")
        p = st.text_input("Password", type="password")
        if st.button("Login"):
            role = authenticate(u, p)
            if role:
                st.session_state.logged_in = True
                st.session_state.username = u
                st.session_state.role = role
                st.rerun()
            else:
                st.error("Invalid credentials")

    with register:
        ru = st.text_input("New Username")
        rp = st.text_input("New Password", type="password")
        role = st.selectbox("Role", ["employee", "hr"])
        if st.button("Register"):
            register_user(ru, rp, role)
            st.success("Registration successful")

    st.markdown("</div></div>", unsafe_allow_html=True)
    st.stop()

# =================================================
# EMPLOYEE DASHBOARD
# =================================================
if st.session_state.role == "employee":
    st.title(f" Employee Dashboard – {st.session_state.username}")

    mode = st.radio("Select Mode", ["Text", "Voice", "Camera"])
# Reset auto trigger when mode changes
    if st.session_state.last_mode != mode:
        st.session_state.auto_triggered = False
        st.session_state.last_mode = mode
    if mode == "Text":
        text = st.text_area("Enter text")
        if st.button("Detect Emotion"):
            st.session_state.emotion = text_emotion(text)
            log_emotion(st.session_state.username, st.session_state.emotion)

    elif mode == "Voice":
        st.info(" Recording will start automatically...")
        if not st.session_state.auto_triggered:
            st.session_state.auto_triggered = True
            st.session_state.emotion = voice_emotion()
            log_emotion(st.session_state.username, st.session_state.emotion)

    else:
        st.info(" Camera started automatically (10 seconds)")
        if not st.session_state.auto_triggered:
            st.session_state.auto_triggered = True

            cap = cv2.VideoCapture(0)
            frame_box = st.empty()
            detected = "neutral"
            start = time.time()

            while time.time() - start < 10:
                ret, frame = cap.read()
                if not ret:
                    break
                try:
                    result = DeepFace.analyze(
                        frame,
                        actions=["emotion"],
                        enforce_detection=False
                    )
                    detected = normalize_emotion(
                        result[0]["dominant_emotion"]
                    )
                except:
                    pass

                frame_box.image(frame, channels="BGR")

            cap.release()
            frame_box.empty()

            st.session_state.emotion = detected
            log_emotion(st.session_state.username, detected)

# ---------------- RESULT DISPLAY ----------------
    if st.session_state.emotion:
        st.success(f"Detected Emotion: {st.session_state.emotion}")
        for t in recommend_tasks(st.session_state.emotion):
            st.write("•", t)

        if detect_stress(st.session_state.username):
            st.warning(" Stress detected")

        if detect_burnout(st.session_state.username):
            st.error(" Burnout risk detected")

# =================================================
# HR DASHBOARD
# =================================================
if st.session_state.role == "hr":
    st.title(f" HR Dashboard – {st.session_state.username}")

    df = fetch_emotions()

    if df.empty:
        st.warning("No emotion data available yet.")
        st.stop()

    required_cols = {"employee", "emotion"}
    if not required_cols.issubset(df.columns):
        st.error("Database schema mismatch. Required columns missing.")
        st.stop()

    st.subheader(" All Emotion Logs")
    st.dataframe(df, use_container_width=True)

    st.subheader(" Emotion Distribution")
    st.bar_chart(df["emotion"].value_counts())

    st.subheader(" Burnout Risk Employees")
    st.caption("Criteria: ≥ 5 emotion logs AND ≥ 70% stress")

    burnout_df = get_burnout_employees()

    if burnout_df.empty:
        st.success("No employees currently at burnout risk ")
    else:
        st.error("Employees at HIGH Burnout Risk ")
        st.dataframe(burnout_df, use_container_width=True)


# =================================================
# LOGOUT
# =================================================
if st.button("Logout"):
    st.session_state.logged_in = False
    st.session_state.emotion = None
    st.rerun()
