# bloomwell_final_v4.py
# Save this in the same folder as preeclampsia_rf_model.pkl
# Run: streamlit run bloomwell_final_v4.py --theme.base=light

import streamlit as st
import pandas as pd
import numpy as np
import pickle
import io
import time
import matplotlib.pyplot as plt
from datetime import datetime

# Optional PDF export support
try:
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.pagesizes import A4
    REPORTLAB_AVAILABLE = True
except Exception:
    REPORTLAB_AVAILABLE = False

# ---------------- Configuration ----------------
MODEL_FILE = "preeclampsia_rf_model.pkl"
NUM_TO_LABEL = {0: "High Risk", 1: "Low Risk", 2: "Mid Risk"}
LABEL_COLORS = {"High Risk": "#ff9ba0", "Mid Risk": "#ffd9b8", "Low Risk": "#cff7e6"}

TIP_POOL = [
    "Drink a glass of water — hydration supports healthy blood flow.",
    "Monitor blood pressure twice weekly and report sudden rises.",
    "Have a protein-rich snack to stabilize blood sugar.",
    "Try 10 minutes of slow breathing to ease tension.",
    "Limit heavy salty meals today — watch fluid retention.",
    "Aim for 7–9 hours sleep — good rest supports BP control.",
    "A short gentle walk improves circulation (check with provider).",
    "Keep antenatal appointments — early detection prevents complications."
]

AFFIRMATIONS = {
    "😊 Happy": "You radiate warmth — keep enjoying the small joys.",
    "🙂 Calm": "Breathe slowly — your calm is a superpower.",
    "😐 Neutral": "Small steps count. You are moving forward.",
    "😔 Tired": "Rest is progress — be gentle with yourself today.",
    "😟 Worried": "It’s okay to pause. One breath at a time."
}

# ---------------- Helpers ----------------
def load_model(path):
    try:
        with open(path, "rb") as f:
            m = pickle.load(f)
        return m
    except Exception as e:
        st.warning(f"Model not loaded: {e}")
        return None

def draw_compact_bar(probs):
    labels = list(probs.keys())
    vals = [probs[l] for l in labels]
    fig, ax = plt.subplots(figsize=(4.2,1.3), dpi=96)
    colors = [LABEL_COLORS.get(l, "#ddd") for l in labels]
    bars = ax.bar(labels, vals, color=colors, edgecolor="#ffffff", linewidth=0.6)
    ax.set_ylim(0,1)
    ax.set_xticklabels(labels, fontsize=9)
    ax.set_yticks([])
    for bar, v in zip(bars, vals):
        ax.text(bar.get_x() + bar.get_width()/2, v + 0.03, f"{v:.2f}", ha='center', fontsize=8, color="#3b2b34")
    plt.tight_layout()
    st.pyplot(fig)

def make_pdf_report(entry):
    if not REPORTLAB_AVAILABLE:
        st.error("reportlab not installed (optional) — install with `pip install reportlab` to enable PDF export.")
        return None
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    styles = getSampleStyleSheet()
    content = []
    content.append(Paragraph("BloomWell — Preeclampsia Risk Report", styles["Title"]))
    content.append(Spacer(1,12))
    content.append(Paragraph(f"Generated: {entry['timestamp']}", styles["Normal"]))
    content.append(Spacer(1,8))
    content.append(Paragraph(f"Prediction: <b>{entry['prediction']}</b>", styles["Normal"]))
    content.append(Spacer(1,6))
    content.append(Paragraph("Inputs:", styles["Heading3"]))
    for k,v in entry['input'].items():
        content.append(Paragraph(f"{k}: {v}", styles["Normal"]))
    content.append(Spacer(1,8))
    content.append(Paragraph("Probabilities:", styles["Heading3"]))
    content.append(Paragraph(f"High Risk: {entry.get('prob_high',0):.2f}", styles["Normal"]))
    content.append(Paragraph(f"Mid Risk: {entry.get('prob_mid',0):.2f}", styles["Normal"]))
    content.append(Paragraph(f"Low Risk: {entry.get('prob_low',0):.2f}", styles["Normal"]))
    content.append(Spacer(1,12))
    content.append(Paragraph("⚠️ This report is for educational/demo use only — not a medical diagnosis.", styles["Italic"]))
    doc.build(content)
    buffer.seek(0)
    return buffer

def csv_bytes_from_history(history):
    b = io.BytesIO()
    df = pd.DataFrame(history)
    df.to_csv(b, index=False)
    b.seek(0)
    return b

# ---------------- Load model ----------------
model = load_model(MODEL_FILE)

# ---------------- Session state ----------------
if "profile" not in st.session_state:
    st.session_state["profile"] = {"name":"", "due_month":"", "age":28}
if "history" not in st.session_state:
    st.session_state["history"] = []
if "mood_entries" not in st.session_state:
    st.session_state["mood_entries"] = []
if "water_log" not in st.session_state:
    st.session_state["water_log"] = []
if "sleep_log" not in st.session_state:
    st.session_state["sleep_log"] = []
if "tip_index" not in st.session_state:
    st.session_state["tip_index"] = 0
if "streak_days" not in st.session_state:
    st.session_state["streak_days"] = 0
if "last_checkin_date" not in st.session_state:
    st.session_state["last_checkin_date"] = ""
if "daily_blossom_done" not in st.session_state:
    st.session_state["daily_blossom_done"] = False
if "mood_animation" not in st.session_state:
    st.session_state["mood_animation"] = ""

# ---------------- Page and CSS ----------------
st.set_page_config(page_title="BloomWell — Blush & Lavender", page_icon="🌸", layout="wide")

CSS = """
<style>
/* Blush (slightly darker) + lavender gradient background */
[data-testid="stAppViewContainer"] {
  background: linear-gradient(135deg, #F0AEB7 0%, #EAD7FF 50%, #FFEAF7 100%);
  color: #3b2b34;
  font-family: 'Quicksand', 'Nunito', Arial, sans-serif;
}

/* Sidebar lavender with readable text */
[data-testid="stSidebar"] {
  background: linear-gradient(180deg, #F7EAF8, #EDE6FF);
  color: #3b2b34;
}

/* remove default small captions if present */
.stSidebar div, .stSidebar p {
  color: #3b2b34 !important;
}

/* Make inputs look soft off-white/peach */
input, textarea {
  background: #fff2ee !important;
  color: #3b2b34 !important;
}

/* Card style */
.card {
  background: rgba(255,255,255,0.98);
  border-radius: 14px;
  padding: 18px;
  box-shadow: 0 10px 28px rgba(59,43,52,0.06);
  margin-bottom: 14px;
}

/* buttons: pastel lavender with black text */
.stButton > button {
  background: linear-gradient(90deg,#EAD8FF,#F3DFF8);
  color: #2f1f26;
  border-radius: 12px;
  font-weight: 700;
  border: none;
}

/* input label color */
label, .css-1d391kg, .css-13sdm1f {
  color: #3b2b34 !important;
}

/* floating petals (medium speed) */
.floating-petals {
  position: relative;
  height: 160px;
  overflow: visible;
}
@keyframes petalFloat {
  0% { transform: translateY(30px) translateX(0); opacity: 0; }
  40% { opacity: 0.95; }
  100% { transform: translateY(-110px) translateX(15px); opacity: 0; }
}
.petal {
  position: absolute;
  width: 34px;
  height: 34px;
  border-radius: 50% 50% 50% 0;
  transform: rotate(45deg);
  opacity: 0;
  animation: petalFloat 6.8s infinite;
  filter: blur(0.4px);
}
.petal.p1 { left: 4%; animation-delay: 0s; background: #ff9aa2;}
.petal.p2 { left: 22%; animation-delay: 1.0s; background: #ffb7c5;}
.petal.p3 { left: 44%; animation-delay: 0.6s; background: #f3e8ff;}
.petal.p4 { left: 64%; animation-delay: 2.0s; background: #ffd9e6;}
.petal.p5 { left: 84%; animation-delay: 1.4s; background: #ffe6f2;}

/* floating hearts on home */
.heart {
  position: absolute;
  width: 20px;
  height: 18px;
  transform: rotate(-12deg);
  opacity: 0.9;
  animation: floatHeart 7.2s infinite;
}
@keyframes floatHeart {
  0% { transform: translateY(25px) translateX(0) scale(0.8); opacity: 0; }
  30% { opacity: 0.9; transform: translateY(-10px) translateX(6px) scale(1); }
  100% { transform: translateY(-140px) translateX(20px) scale(0.8); opacity: 0; }
}
.heart.h1 { left: 12%; animation-delay: 0.4s; background: linear-gradient(90deg,#fff,#ffd1dc); border-radius: 6px 14px 14px 14px; }
.heart.h2 { left: 36%; animation-delay: 1.2s; background: linear-gradient(90deg,#fff,#ffd6e0); border-radius: 6px 14px 14px 14px; }
.heart.h3 { left: 58%; animation-delay: 0.8s; background: linear-gradient(90deg,#fff,#ffb3bb); border-radius: 6px 14px 14px 14px; }
.heart.h4 { left: 78%; animation-delay: 1.6s; background: linear-gradient(90deg,#fff,#ffdedd); border-radius: 6px 14px 14px 14px; }

/* header - top aligned */
.header-title {
  margin-top: 6px;
  margin-bottom: 6px;
  font-weight: 700;
  color: #36242b;
  font-size: 28px;
}

/* Tip card style */
.tip-card {
  background: linear-gradient(90deg,#fff2f4,#f3e8ff);
  padding: 12px;
  border-radius: 12px;
  box-shadow: 0 6px 14px rgba(59,43,52,0.04);
}

/* mood microanimation containers */
.anim {
  position: relative;
  height: 160px;
  overflow: visible;
}

/* small bursts: hearts/stars/leaves/bubbles/waves */
.burst span {
  position: absolute;
  opacity: 0;
  animation-duration: 1.6s;
  animation-fill-mode: forwards;
}

/* happy hearts */
@keyframes happyBurst {
  0% { transform: translateY(0) scale(0.6); opacity: 0; }
  25% { opacity: 0.95; }
  100% { transform: translateY(-140px) translateX(30px) scale(1.0); opacity: 0; }
}

/* calm stars */
@keyframes calmStar {
  0% { transform: translateY(0) scale(0.6); opacity: 0; }
  30% { opacity: 0.9; }
  100% { transform: translateY(-90px) translateX(-20px) scale(1); opacity: 0; }
}

/* leaf drift */
@keyframes leafDrift {
  0% { transform: translateY(0) rotate(-25deg); opacity: 0; }
  30% { opacity: 0.95; }
  100% { transform: translateY(-110px) translateX(20px) rotate(6deg); opacity: 0; }
}

/* bubble */
@keyframes bubbleUp {
  0% { transform: translateY(0) scale(0.6); opacity: 0; }
  30% { opacity: 0.85; }
  100% { transform: translateY(-130px) scale(1.0); opacity: 0; }
}

/* wave */
@keyframes waveRise {
  0% { transform: translateY(0) scaleX(0.4); opacity: 0; }
  30% { opacity: 0.9; }
  100% { transform: translateY(-80px) scaleX(1); opacity: 0; }
}

/* footer */
.footer {
  text-align: center;
  color: #5a4350;
  padding: 12px 0;
  font-size: 14px;
}
</style>
"""

st.markdown(CSS, unsafe_allow_html=True)

# ---------------- Sidebar ----------------
st.sidebar.markdown("## 🌸 BloomWell")
# remove extra caption; make nav icons
page = st.sidebar.radio("Navigate", ["Home", "Predictor", "Trackers", "Mood", "Dashboard", "Daily Blossoms", "About"])

# ---------- HOME ----------
if page == "Home":
    st.markdown("<div class='card'>", unsafe_allow_html=True)

    # Petals + hearts block
    st.markdown(
        "<div class='floating-petals'>"
        "<div class='petal p1'></div>"
        "<div class='petal p2'></div>"
        "<div class='petal p3'></div>"
        "<div class='petal p4'></div>"
        "<div class='petal p5'></div>"
        "<div class='heart h1'></div>"
        "<div class='heart h2'></div>"
        "<div class='heart h3'></div>"
        "<div class='heart h4'></div>"
        "</div>",
        unsafe_allow_html=True
    )

    # Header top-centered
    st.markdown("<h1 class='header-title' style='text-align:center;'>🌼 Welcome to BloomWell</h1>", unsafe_allow_html=True)
    st.markdown("<p style='text-align:center; color:#3b2b34; margin-top:-6px;'>Where care meets calm. Track your health, reflect on your mood, and grow in gentle awareness — every day.</p>", unsafe_allow_html=True)
    st.write("")

    # Profile inputs & summary (inputs now off-white peach)
    col1, col2 = st.columns([2,1])
    with col1:
        st.markdown("#### 👩‍⚕️ Your Profile")
        name = st.text_input("Name", st.session_state["profile"]["name"], key="pname")
        due = st.text_input("Due month (optional)", st.session_state["profile"]["due_month"], key="pdue")
        age = st.number_input("Age", 15, 50, st.session_state["profile"]["age"], key="page")
        if st.button("Save profile"):
            st.session_state["profile"] = {"name": name, "due_month": due, "age": age}
            st.success("Profile saved 🌷")
            today = datetime.now().strftime("%Y-%m-%d")
            if st.session_state["last_checkin_date"] != today:
                st.session_state["streak_days"] += 1
                st.session_state["last_checkin_date"] = today
    with col2:
        st.markdown("<div style='padding:12px; background: linear-gradient(90deg,#fff6f8,#f7eeff); border-radius:10px;'>", unsafe_allow_html=True)
        display_name = st.session_state["profile"].get("name") or "Friend"
        st.markdown(f"**Hey {display_name}, gentle progress is still progress 💕**")
        st.markdown(f"Age: **{st.session_state['profile']['age']}**")
        if st.session_state["profile"].get("due_month"):
            st.markdown(f"Due: **{st.session_state['profile']['due_month']}**")
        st.markdown(f"Wellness streak: **{st.session_state['streak_days']} days** 🌷")
        st.markdown("</div>", unsafe_allow_html=True)

    st.write("")
    # Tip of the day (prettier lavender card)
    tip_idx = st.session_state["tip_index"]
    tip = TIP_POOL[tip_idx % len(TIP_POOL)]
    st.markdown("<div class='tip-card'>", unsafe_allow_html=True)
    st.markdown("#### 🌟 Tip of the Day")
    st.markdown(f"<div style='padding:10px 8px; border-radius:8px; background:#fff6f8; color:#3b2b34;'>{tip}</div>", unsafe_allow_html=True)
    if st.button("Show another tip"):
        st.session_state["tip_index"] += 1
        st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("</div>", unsafe_allow_html=True)

# ---------- PREDICTOR ----------
elif page == "Predictor":
    st.markdown("<div class='card'>", unsafe_allow_html=True)
    st.markdown("### 🩺 Preeclampsia Risk Predictor")
    st.markdown("<small style='color:#3b2b34;'>Enter routine antenatal vitals. Model returns category + confidence.</small>", unsafe_allow_html=True)
    st.write("")
    default_age = st.session_state["profile"].get("age", 28)
    c1, c2, c3 = st.columns(3)
    with c1:
        age = st.number_input("Age (years)", 15, 50, default_age)
        sysbp = st.number_input("Systolic BP (mmHg)", 70, 220, 120)
    with c2:
        diabp = st.number_input("Diastolic BP (mmHg)", 40, 150, 80)
        bs = st.number_input("Blood Sugar (mmol/L)", 3.0, 20.0, 5.5, step=0.1)
    with c3:
        temp = st.number_input("Body Temp (°F)", 95.0, 105.0, 98.4, step=0.1)
        hr = st.number_input("Heart Rate (bpm)", 40, 160, 78)

    if st.button("Analyze"):
        if model is None:
            st.error("Model not loaded. Put preeclampsia_rf_model.pkl in this folder.")
        else:
            prog = st.progress(0)
            with st.spinner("Analyzing — please wait..."):
                for p in range(0,101,12):
                    prog.progress(p)
                    time.sleep(0.04)

            inp = pd.DataFrame([{
                "Age": int(age),
                "SystolicBP": int(sysbp),
                "DiastolicBP": int(diabp),
                "BS": float(bs),
                "BodyTemp": float(temp),
                "HeartRate": int(hr)
            }])
            pred_num = model.predict(inp)[0]

            try:
                prob_arr = model.predict_proba(inp)[0]
                probs = {}
                for clsnum, pval in zip(model.classes_, prob_arr):
                    label = NUM_TO_LABEL.get(int(clsnum), str(clsnum))
                    probs[label] = float(pval)
            except Exception:
                probs = {v:0.0 for v in NUM_TO_LABEL.values()}
                probs[NUM_TO_LABEL.get(int(pred_num))] = 1.0

            pred_label = NUM_TO_LABEL.get(int(pred_num), str(pred_num))
            color = LABEL_COLORS.get(pred_label, "#fff1f2")

            # pretty result box
            st.markdown(f"<div style='padding:14px; border-radius:12px; background:{color}; text-align:center; box-shadow: 0 6px 12px rgba(0,0,0,0.05);'><h2 style='margin:6px 0; color:#3b2b34'>{pred_label}</h2><div style='color:#3b2b34'>Confidence: {probs.get(pred_label,0):.2f}</div></div>", unsafe_allow_html=True)

            draw_compact_bar(probs)

            # store history
            entry = {
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "input": {"Age": age, "SystolicBP": sysbp, "DiastolicBP": diabp, "BS": bs, "BodyTemp": temp, "HeartRate": hr},
                "prediction": pred_label,
                "prob_high": probs.get("High Risk",0.0),
                "prob_mid": probs.get("Mid Risk",0.0),
                "prob_low": probs.get("Low Risk",0.0)
            }
            st.session_state["history"].insert(0, entry)

            if REPORTLAB_AVAILABLE:
                pdfbuf = make_pdf_report(entry)
                st.download_button("📄 Download Report (PDF)", data=pdfbuf, file_name="bloomwell_prediction.pdf")
            else:
                st.caption("Install reportlab to enable PDF export: pip install reportlab")
    st.markdown("</div>", unsafe_allow_html=True)

# ---------- TRACKERS ----------
elif page == "Trackers":
    st.markdown("<div class='card'>", unsafe_allow_html=True)
    st.markdown("### 💧 Trackers — Hydration & Sleep")
    st.write("Interactive trackers with motivating feedback and streak support.")

    col1, col2 = st.columns(2)
    with col1:
        st.markdown("#### 💧 Water Tracker")
        cup_size = 0.25
        goal = st.number_input("Daily goal (L)", 1.0, 5.0, 2.0, key="goal_w")
        consumed = st.session_state.get("w_consumed", 0.0)
        st.write(f"Goal: **{goal} L**")
        cols = st.columns(8)
        cups_needed = int(min(8, max(1, round(goal / cup_size))))
        for i in range(cups_needed):
            if cols[i].button("🥤", key=f"cup_btn_{i}"):
                consumed = consumed + cup_size
                st.session_state["w_consumed"] = consumed
        st.write(f"Consumed: **{consumed:.2f} L**")
        prog = min(consumed / goal, 1.0)
        st.progress(int(prog * 100))
        # motivating text
        if prog <= 0.3:
            st.info("💦 Keep going — small sips add up! You can do it.")
        elif prog < 1.0:
            st.success("🌟 Nice — you're getting closer to your goal!")
        else:
            st.success("🌸 Hydration queen! Goal crushed — treat yourself with a little rest.")

        reflection = st.text_input("Reflection (one line)", "")
        if st.button("Save water entry"):
            st.session_state["water_log"].insert(0, {
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "goal": goal, "consumed": consumed, "reflection": reflection
            })
            st.success("Water entry saved 🌊")
            today = datetime.now().strftime("%Y-%m-%d")
            if st.session_state["last_checkin_date"] != today:
                st.session_state["streak_days"] += 1
                st.session_state["last_checkin_date"] = today
    with col2:
        st.markdown("#### 💤 Sleep Tracker")
        hours = st.slider("Hours slept", 0, 12, 7, key="sleep_hours")
        quality = st.selectbox("Sleep quality", ["Poor", "Average", "Good", "Excellent"], key="sleep_quality")
        # feedback
        if hours < 6:
            st.warning("😴 Try to rest more — your body needs it.")
        elif hours >= 8:
            st.success("💫 Lovely rest — your body appreciates the recharge.")
        else:
            st.info("🌙 Decent sleep — keep aiming for consistency.")
        if st.button("Save sleep entry"):
            st.session_state["sleep_log"].insert(0, {
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "hours": hours, "quality": quality
            })
            st.success("Sleep entry saved 🌙")
            today = datetime.now().strftime("%Y-%m-%d")
            if st.session_state["last_checkin_date"] != today:
                st.session_state["streak_days"] += 1
                st.session_state["last_checkin_date"] = today
    st.markdown("</div>", unsafe_allow_html=True)

# ---------- MOOD ----------
elif page == "Mood":
    st.markdown("<div class='card'>", unsafe_allow_html=True)
    st.markdown("### 🌈 Mood & Mindfulness")
    st.write("Tap an icon to log mood. Each log shows an affirmation and a delightful animation.")

    moods = [
        ("😊 Happy", "You radiate positivity today!"),
        ("🙂 Calm", "Breathe in peace."),
        ("😐 Neutral", "Small steps are progress."),
        ("😔 Tired", "Rest is productive."),
        ("😟 Worried", "You are allowed to take breaks.")
    ]
    cols = st.columns(len(moods))
    selected_mood = None
    for i, (label, aff) in enumerate(moods):
        if cols[i].button(label, key=f"moodbtn_{i}"):
            selected_mood = label
            st.session_state["mood_animation"] = label

    # show full-ish animation container when mood logged
    anim_slot = st.empty()
    if st.session_state.get("mood_animation"):
        mood_label = st.session_state["mood_animation"]
        if mood_label == "😊 Happy":
            # hearts confetti
            html = "<div class='anim' style='text-align:center;'>"
            for n, (left, top, delay, color) in enumerate([(20,120,0,'#ff9aa2'),(40,100,0.12,'#ffd6e0'),(60,130,0.22,'#ffb7c5'),(80,110,0.34,'#ffe6f2')]):
                html += f"<div class='burst' style='left:{left}px; top:{top}px; position:absolute;'><span style='width:14px;height:14px;background:{color};border-radius:4px; animation-delay:{delay}s; animation-name:happyBurst;'></span></div>"
            html += "</div>"
        elif mood_label == "🙂 Calm":
            html = "<div class='anim' style='text-align:center;'>"
            for n, (left, top, delay) in enumerate([(30,120,0),(50,105,0.12),(70,125,0.22)]):
                html += f"<div class='burst' style='left:{left}px; top:{top}px; position:absolute;'><span style='width:10px;height:10px;background:#fff9c8;border-radius:2px; animation-delay:{delay}s; animation-name:calmStar;'></span></div>"
            html += "</div>"
        elif mood_label == "😐 Neutral":
            html = "<div class='anim' style='text-align:center;'>"
            for n, (left, top, delay) in enumerate([(25,125,0),(55,105,0.12),(75,125,0.22)]):
                html += f"<div class='burst' style='left:{left}px; top:{top}px; position:absolute;'><span style='width:16px; height:8px; background:linear-gradient(90deg,#e9ffe9,#d6f7d8); border-radius:8px; animation-delay:{delay}s; animation-name:leafDrift;'></span></div>"
            html += "</div>"
        elif mood_label == "😔 Tired":
            html = "<div class='anim' style='text-align:center;'>"
            for n, (left, top, delay) in enumerate([(30,130,0),(50,110,0.1),(70,130,0.2)]):
                html += f"<div class='burst' style='left:{left}px; top:{top}px; position:absolute;'><span style='width:14px;height:14px;background: radial-gradient(circle at 30% 30%, #fff, #eaf8ff); border-radius:50%; animation-delay:{delay}s; animation-name:bubbleUp;'></span></div>"
            html += "</div>"
        else:  # worried
            html = "<div class='anim' style='text-align:center;'>"
            for n, (left, top, delay) in enumerate([(35,120,0),(60,105,0.12)]):
                html += f"<div class='burst' style='left:{left}px; top:{top}px; position:absolute;'><span style='width:40px;height:8px;background:linear-gradient(90deg,#e6f7ff,#dff5ff); border-radius:20px; animation-delay:{delay}s; animation-name:waveRise;'></span></div>"
            html += "</div>"

        anim_slot.markdown(html, unsafe_allow_html=True)
        time.sleep(1.7)
        anim_slot.empty()
        st.session_state["mood_animation"] = ""

    if selected_mood:
        note = st.text_area("Gratitude / Note (optional)", "")
        st.session_state["mood_entries"].insert(0, {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "mood": selected_mood,
            "note": note
        })
        st.success(f"Mood saved: {selected_mood}")
        st.info(f"✨ Affirmation: {AFFIRMATIONS.get(selected_mood,'Be kind to yourself.')}")
        # flower growth logic
        last_dates = [e["timestamp"][:10] for e in st.session_state["mood_entries"][:7]]
        if len(set(last_dates[:3])) >= 3:
            st.markdown("<div style='font-size:16px'>🌸 Your mood flower is blooming! (3+ daily logs)</div>", unsafe_allow_html=True)

    st.markdown("#### Recent mood entries")
    if st.session_state["mood_entries"]:
        dfm = pd.DataFrame(st.session_state["mood_entries"])
        st.dataframe(dfm.head(12), use_container_width=True)
        mapping = {"😊 Happy":5, "🙂 Calm":4, "😐 Neutral":3, "😔 Tired":2, "😟 Worried":1}
        scores = [mapping.get(r["mood"],3) for r in st.session_state["mood_entries"][:20]]
        if len(scores) >= 2:
            fig, ax = plt.subplots(figsize=(6,2.2))
            ax.plot(list(reversed(scores)), marker="o", color="#c38bd8")
            ax.fill_between(range(len(scores)), list(reversed(scores)), color="#f3e8ff", alpha=0.6)
            ax.set_ylim(0,6)
            ax.set_ylabel("Mood Score")
            st.pyplot(fig)
    else:
        st.info("No mood entries yet — tap an emoji above to save one.")
    st.markdown("</div>", unsafe_allow_html=True)

# ---------- DAILY BLOSSOMS ----------
elif page == "Daily Blossoms":
    st.markdown("<div class='card'>", unsafe_allow_html=True)
    st.markdown("### 🌼 Daily Blossoms")
    st.write("A small daily prompt + micro-challenge. Mark it done to grow your streak and get a cute message!")

    tip_idx = st.session_state.get("tip_index", 0)
    tip = TIP_POOL[tip_idx % len(TIP_POOL)]
    st.markdown(f"**Today's Prompt:** {tip}")
    st.write("")
    st.markdown("**Mini challenge:**")
    st.write("- Drink a glass of water now 💧")
    st.write("- Take 2 minutes to stretch or breathe 🌬️")
    if st.button("Mark challenge done"):
        st.session_state["daily_blossom_done"] = True
        today = datetime.now().strftime("%Y-%m-%d")
        if st.session_state["last_checkin_date"] != today:
            st.session_state["streak_days"] += 1
            st.session_state["last_checkin_date"] = today
        # cute completion box
        st.markdown("<div style='padding:12px; border-radius:12px; background: linear-gradient(90deg,#FFF2F6,#F3E8FF); text-align:center; box-shadow:0 6px 12px rgba(0,0,0,0.06);'><h4>✨ You did it, sunshine!</h4><p>One petal closer to your best self 🌸 — take a tiny self-care moment (tea? a stretch?), you earned it.</p></div>", unsafe_allow_html=True)
    if st.button("Another prompt"):
        st.session_state["tip_index"] = (tip_idx + 1) % len(TIP_POOL)
        st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)

# ---------- DASHBOARD ----------
elif page == "Dashboard":
    st.markdown("<div class='card'>", unsafe_allow_html=True)
    st.markdown("### 📊 Dashboard & History")
    st.write("Session history of predictions and trackers — quick snapshot.")

    hist = st.session_state["history"]
    if hist:
        flat = []
        for e in hist:
            row = {
                "timestamp": e["timestamp"],
                "prediction": e["prediction"],
                "prob_high": e.get("prob_high", 0),
                "prob_mid": e.get("prob_mid", 0),
                "prob_low": e.get("prob_low", 0)
            }
            row.update(e["input"])
            flat.append(row)
        df_hist = pd.DataFrame(flat)
        st.dataframe(df_hist, use_container_width=True)

        # metrics & cards
        total_preds = len(df_hist)
        most_common = df_hist["prediction"].mode()[0] if not df_hist["prediction"].empty else "N/A"
        col1, col2, col3 = st.columns(3)
        col1.metric("🩺 Total Predictions", total_preds)
        col2.metric("🌸 Most common", most_common)
        if st.session_state["water_log"]:
            last = st.session_state["water_log"][0]
            pct = int(min(last["consumed"] / last["goal"], 1.0) * 100)
            col3.metric("💧 Today's hydration", f"{pct}%")
        else:
            col3.metric("💧 Today's hydration", "No data")

        # compact trend graph restored
        counts = df_hist["prediction"].value_counts().reindex(["High Risk", "Mid Risk", "Low Risk"]).fillna(0)
        fig, ax = plt.subplots(figsize=(5.2,1.6))
        colors = [LABEL_COLORS.get(i, "#ddd") for i in counts.index]
        ax.bar(counts.index, counts.values, color=colors, edgecolor="#fff")
        ax.set_ylabel("Count")
        st.pyplot(fig)

        st.download_button("⬇️ Download predictions CSV", data=csv_bytes_from_history(flat), file_name="bloomwell_predictions.csv")
    else:
        st.info("No predictions yet — use Predictor to create one.")

    # tracker preview
    st.markdown("#### Tracker history preview")
    if st.session_state["water_log"]:
        dfw = pd.DataFrame(st.session_state["water_log"])
        st.dataframe(dfw.head(6), use_container_width=True)
    else:
        st.info("No water entries yet.")
    if st.session_state["sleep_log"]:
        dfs = pd.DataFrame(st.session_state["sleep_log"])
        st.dataframe(dfs.head(6), use_container_width=True)
    else:
        st.info("No sleep entries yet.")
    st.markdown("</div>", unsafe_allow_html=True)

# ---------- ABOUT ----------
elif page == "About":
    st.markdown("<div class='card' style='text-align:center;'>", unsafe_allow_html=True)
    st.markdown("### 🌿 About BloomWell")
    st.write("BloomWell is a gentle digital companion designed to help women monitor their health and wellness with care, calmness, and color.")
    st.write("Built by students, it combines science with mindfulness — turning a clinical model into a daily moment of self-awareness.")
    st.write("")
    st.markdown("✨ Predict. Reflect. Evolve.")
    st.write("")
    st.markdown("💕 Made with Python, Streamlit, and endless cups of coffee (and maybe a cookie or two 🍪).")
    st.markdown("</div>", unsafe_allow_html=True)

# ---------- FOOTER ----------
st.markdown("<hr>", unsafe_allow_html=True)
st.markdown("<div class='footer'>💕 Made with love and care — BloomWell © 2025</div>", unsafe_allow_html=True)
