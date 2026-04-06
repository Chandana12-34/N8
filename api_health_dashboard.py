import streamlit as st
import requests
import pandas as pd
import time
import smtplib
import json
import os
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime

# ─────────────────────────────────────────────
# PAGE CONFIG
# ─────────────────────────────────────────────
st.set_page_config(
    page_title="API Health Dashboard",
    page_icon="🟢",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ─────────────────────────────────────────────
# CUSTOM CSS
# ─────────────────────────────────────────────
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;700&family=Syne:wght@400;700;800&display=swap');

    html, body, [class*="css"] {
        font-family: 'Syne', sans-serif;
    }
    .stApp {
        background: #0d0f14;
        color: #e2e8f0;
    }
    .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
    }
    h1, h2, h3 {
        font-family: 'Syne', sans-serif !important;
        font-weight: 800;
    }
    .metric-card {
        background: #161b27;
        border: 1px solid #1e2535;
        border-radius: 12px;
        padding: 1.2rem 1.5rem;
        text-align: center;
    }
    .metric-number {
        font-size: 2.5rem;
        font-weight: 800;
        font-family: 'JetBrains Mono', monospace;
    }
    .metric-label {
        font-size: 0.8rem;
        letter-spacing: 0.12em;
        text-transform: uppercase;
        color: #64748b;
        margin-top: 4px;
    }
    .up-badge {
        background: #052e16;
        color: #4ade80;
        border: 1px solid #166534;
        padding: 3px 10px;
        border-radius: 99px;
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.75rem;
        font-weight: 700;
    }
    .down-badge {
        background: #450a0a;
        color: #f87171;
        border: 1px solid #7f1d1d;
        padding: 3px 10px;
        border-radius: 99px;
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.75rem;
        font-weight: 700;
    }
    .log-entry {
        background: #0d1117;
        border-left: 3px solid #1e2535;
        border-radius: 4px;
        padding: 8px 14px;
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.78rem;
        color: #94a3b8;
        margin-bottom: 6px;
    }
    .log-entry.down {
        border-left-color: #ef4444;
        color: #fca5a5;
    }
    .log-entry.up {
        border-left-color: #22c55e;
        color: #86efac;
    }
    .section-title {
        font-size: 0.72rem;
        letter-spacing: 0.2em;
        text-transform: uppercase;
        color: #475569;
        margin-bottom: 1rem;
        padding-bottom: 0.5rem;
        border-bottom: 1px solid #1e2535;
    }
    div[data-testid="stSidebarContent"] {
        background: #0b0e17;
        border-right: 1px solid #1e2535;
    }
    div[data-testid="stSidebarContent"] label {
        color: #94a3b8 !important;
        font-size: 0.8rem;
        letter-spacing: 0.05em;
    }
    .stTextInput input, .stNumberInput input, .stSelectbox select {
        background: #161b27 !important;
        border: 1px solid #1e2535 !important;
        color: #e2e8f0 !important;
        border-radius: 8px !important;
        font-family: 'JetBrains Mono', monospace !important;
    }
    .stButton > button {
        background: #1d4ed8;
        color: white;
        border: none;
        border-radius: 8px;
        font-family: 'Syne', sans-serif;
        font-weight: 700;
        letter-spacing: 0.05em;
        padding: 0.5rem 1rem;
        transition: background 0.2s;
    }
    .stButton > button:hover {
        background: #2563eb;
        color: white;
    }
    table {
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.82rem;
    }
    .stDataFrame {
        border: 1px solid #1e2535;
        border-radius: 10px;
        overflow: hidden;
    }
    div[data-testid="stAlert"] {
        border-radius: 10px;
    }
</style>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────
# SESSION STATE INIT
# ─────────────────────────────────────────────
if "api_list" not in st.session_state:
    st.session_state.api_list = [
        {"name": "JSONPlaceholder Users", "url": "https://jsonplaceholder.typicode.com/users", "group": "Public"},
        {"name": "JSONPlaceholder Posts", "url": "https://jsonplaceholder.typicode.com/posts", "group": "Public"},
    ]

if "history" not in st.session_state:
    st.session_state.history = []

if "last_results" not in st.session_state:
    st.session_state.last_results = []

HISTORY_FILE = "api_health_history.json"

# ─────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────
def check_api(api_name, url, group=""):
    try:
        start = time.time()
        response = requests.get(url, timeout=5)
        latency = round((time.time() - start) * 1000, 2)
        status = "UP" if response.status_code == 200 else "DEGRADED"
        return {
            "API Name": api_name,
            "Group": group,
            "URL": url,
            "Status": status,
            "Code": response.status_code,
            "Response Time (ms)": latency,
            "Checked At": datetime.now().strftime("%H:%M:%S"),
        }
    except Exception:
        return {
            "API Name": api_name,
            "Group": group,
            "URL": url,
            "Status": "DOWN",
            "Code": "—",
            "Response Time (ms)": "Timeout",
            "Checked At": datetime.now().strftime("%H:%M:%S"),
        }


def run_checks():
    results = []
    for api in st.session_state.api_list:
        result = check_api(api["name"], api["url"], api.get("group", ""))
        results.append(result)
    st.session_state.last_results = results

    # append to history (keep last 200)
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    for r in results:
        st.session_state.history.append({**r, "Timestamp": ts})
    if len(st.session_state.history) > 200:
        st.session_state.history = st.session_state.history[-200:]

    # persist to file
    try:
        with open(HISTORY_FILE, "w") as f:
            json.dump(st.session_state.history, f)
    except Exception:
        pass

    return results


def send_alert_email(down_apis, smtp_host, smtp_port, sender, password, recipient):
    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = f"🚨 API Health Alert — {len(down_apis)} API(s) DOWN"
        msg["From"] = sender
        msg["To"] = recipient

        body = "The following APIs are DOWN:\n\n"
        for api in down_apis:
            body += f"  • {api['API Name']} ({api['URL']}) — Code: {api['Code']}\n"
        body += f"\nChecked at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"

        msg.attach(MIMEText(body, "plain"))

        with smtplib.SMTP_SSL(smtp_host, smtp_port) as server:
            server.login(sender, password)
            server.sendmail(sender, recipient, msg.as_string())
        return True
    except Exception as e:
        return str(e)


def load_history_from_file():
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE) as f:
                st.session_state.history = json.load(f)
        except Exception:
            pass


# ─────────────────────────────────────────────
# LOAD PERSISTED HISTORY ON START
# ─────────────────────────────────────────────
if not st.session_state.history:
    load_history_from_file()

# ─────────────────────────────────────────────
# SIDEBAR
# ─────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 🟢 API Monitor")
    st.markdown("---")

    # ── Add API ──
    st.markdown('<div class="section-title">Add API</div>', unsafe_allow_html=True)
    new_name = st.text_input("Name", placeholder="Payments API")
    new_url  = st.text_input("URL",  placeholder="https://api.example.com/health")
    new_grp  = st.text_input("Group (optional)", placeholder="Backend")

    if st.button("➕  Add API", use_container_width=True):
        if new_name and new_url:
            st.session_state.api_list.append({"name": new_name, "url": new_url, "group": new_grp})
            st.success(f"Added {new_name}")

    # ── CSV Upload ──
    st.markdown('<div class="section-title" style="margin-top:1.4rem;">Bulk Import (CSV)</div>', unsafe_allow_html=True)
    uploaded = st.file_uploader("CSV with columns: name, url, group", type=["csv"])
    if uploaded:
        df_up = pd.read_csv(uploaded)
        for _, row in df_up.iterrows():
            st.session_state.api_list.append({
                "name":  str(row.get("name", "Unknown")),
                "url":   str(row.get("url", "")),
                "group": str(row.get("group", ""))
            })
        st.success(f"Imported {len(df_up)} APIs")

    # ── Auto Refresh ──
    st.markdown('<div class="section-title" style="margin-top:1.4rem;">Auto-Refresh</div>', unsafe_allow_html=True)
    auto_refresh = st.toggle("Enable Auto-Refresh", value=False)
    refresh_interval = st.slider("Interval (seconds)", 10, 120, 30, disabled=not auto_refresh)

    # ── Email Alerts ──
    st.markdown('<div class="section-title" style="margin-top:1.4rem;">Email Alerts</div>', unsafe_allow_html=True)
    enable_email = st.toggle("Enable Email Alerts", value=False)
    if enable_email:
        smtp_host  = st.text_input("SMTP Host",   value="smtp.gmail.com")
        smtp_port  = st.number_input("SMTP Port", value=465, step=1)
        email_from = st.text_input("From Email")
        email_pass = st.text_input("App Password", type="password")
        email_to   = st.text_input("Alert Recipient")

    # ── Manage list ──
    st.markdown('<div class="section-title" style="margin-top:1.4rem;">Manage APIs</div>', unsafe_allow_html=True)
    if st.session_state.api_list:
        remove_name = st.selectbox("Remove API", ["—"] + [a["name"] for a in st.session_state.api_list])
        if st.button("🗑  Remove", use_container_width=True):
            if remove_name != "—":
                st.session_state.api_list = [a for a in st.session_state.api_list if a["name"] != remove_name]
                st.rerun()

    if st.button("🧹  Clear History", use_container_width=True):
        st.session_state.history = []
        if os.path.exists(HISTORY_FILE):
            os.remove(HISTORY_FILE)

# ─────────────────────────────────────────────
# HEADER
# ─────────────────────────────────────────────
col_h1, col_h2 = st.columns([6, 2])
with col_h1:
    st.markdown("# API Health Dashboard")
    st.markdown(f"<span style='color:#475569;font-size:0.85rem;font-family:JetBrains Mono,monospace;'>Last check: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</span>", unsafe_allow_html=True)
with col_h2:
    if st.button("⚡  Run Check Now", use_container_width=True):
        run_checks()

# ─────────────────────────────────────────────
# TRIGGER AUTO-REFRESH CHECK
# ─────────────────────────────────────────────
if auto_refresh:
    run_checks()

# Run on first load if no results yet
if not st.session_state.last_results and st.session_state.api_list:
    run_checks()

results = st.session_state.last_results

# ─────────────────────────────────────────────
# SUMMARY METRICS
# ─────────────────────────────────────────────
st.markdown("---")

df_r = pd.DataFrame(results) if results else pd.DataFrame()

total = len(df_r)
up    = len(df_r[df_r["Status"] == "UP"])    if not df_r.empty else 0
down  = len(df_r[df_r["Status"] == "DOWN"])  if not df_r.empty else 0
deg   = len(df_r[df_r["Status"] == "DEGRADED"]) if not df_r.empty else 0

c1, c2, c3, c4 = st.columns(4)

with c1:
    st.markdown(f"""<div class="metric-card">
        <div class="metric-number" style="color:#60a5fa">{total}</div>
        <div class="metric-label">Total APIs</div>
    </div>""", unsafe_allow_html=True)
with c2:
    st.markdown(f"""<div class="metric-card">
        <div class="metric-number" style="color:#4ade80">{up}</div>
        <div class="metric-label">APIs Up</div>
    </div>""", unsafe_allow_html=True)
with c3:
    st.markdown(f"""<div class="metric-card">
        <div class="metric-number" style="color:#f87171">{down}</div>
        <div class="metric-label">APIs Down</div>
    </div>""", unsafe_allow_html=True)
with c4:
    health_pct = round((up / total) * 100) if total else 0
    color = "#4ade80" if health_pct == 100 else "#facc15" if health_pct >= 50 else "#f87171"
    st.markdown(f"""<div class="metric-card">
        <div class="metric-number" style="color:{color}">{health_pct}%</div>
        <div class="metric-label">Health Score</div>
    </div>""", unsafe_allow_html=True)

# ─────────────────────────────────────────────
# ALERTS
# ─────────────────────────────────────────────
st.markdown("")
if down > 0:
    st.error(f"⚠️  **{down} API(s) are DOWN** — Immediate attention required!")
    if enable_email and email_from and email_pass and email_to:
        down_apis = [r for r in results if r["Status"] == "DOWN"]
        result_email = send_alert_email(down_apis, smtp_host, int(smtp_port), email_from, email_pass, email_to)
        if result_email is True:
            st.success("📧 Alert email sent successfully.")
        else:
            st.warning(f"Email failed: {result_email}")
elif total > 0:
    st.success("✅  All systems operational.")

# ─────────────────────────────────────────────
# RESULTS TABLE
# ─────────────────────────────────────────────
st.markdown("---")
st.markdown('<div class="section-title">Live Status</div>', unsafe_allow_html=True)

if not df_r.empty:
    # Render row-by-row with custom badges
    header_cols = st.columns([2.5, 1.5, 1.2, 1, 1.5, 1])
    headers = ["API Name", "Group", "Status", "Code", "Response (ms)", "Checked At"]
    for col, h in zip(header_cols, headers):
        col.markdown(f"<span style='color:#475569;font-size:0.75rem;letter-spacing:.1em;text-transform:uppercase;'>{h}</span>", unsafe_allow_html=True)

    st.markdown("<hr style='margin:6px 0;border-color:#1e2535;'>", unsafe_allow_html=True)

    for _, row in df_r.iterrows():
        cols = st.columns([2.5, 1.5, 1.2, 1, 1.5, 1])
        cols[0].markdown(f"<span style='font-weight:700;color:#e2e8f0;'>{row['API Name']}</span>", unsafe_allow_html=True)
        cols[1].markdown(f"<span style='color:#64748b;font-size:0.82rem;'>{row['Group'] or '—'}</span>", unsafe_allow_html=True)

        if row["Status"] == "UP":
            badge = f'<span class="up-badge">● UP</span>'
        else:
            badge = f'<span class="down-badge">● {row["Status"]}</span>'
        cols[2].markdown(badge, unsafe_allow_html=True)

        code_color = "#4ade80" if str(row["Code"]).startswith("2") else "#f87171"
        cols[3].markdown(f"<span style='font-family:JetBrains Mono,monospace;font-size:0.82rem;color:{code_color};'>{row['Code']}</span>", unsafe_allow_html=True)

        rt = row["Response Time (ms)"]
        rt_color = "#4ade80" if isinstance(rt, (int, float)) and rt < 300 else "#facc15" if isinstance(rt, (int, float)) else "#f87171"
        cols[4].markdown(f"<span style='font-family:JetBrains Mono,monospace;font-size:0.82rem;color:{rt_color};'>{rt}</span>", unsafe_allow_html=True)

        cols[5].markdown(f"<span style='color:#475569;font-size:0.78rem;font-family:JetBrains Mono,monospace;'>{row['Checked At']}</span>", unsafe_allow_html=True)

        st.markdown("<hr style='margin:4px 0;border-color:#0f1520;'>", unsafe_allow_html=True)
else:
    st.info("No APIs configured yet. Add some from the sidebar!")

# ─────────────────────────────────────────────
# HISTORY / LOGS
# ─────────────────────────────────────────────
st.markdown("---")
st.markdown('<div class="section-title">History Log (Last 50 Events)</div>', unsafe_allow_html=True)

if st.session_state.history:
    recent = list(reversed(st.session_state.history[-50:]))
    for entry in recent:
        cls = "down" if entry["Status"] == "DOWN" else "up"
        icon = "↓" if entry["Status"] == "DOWN" else "↑"
        st.markdown(
            f'<div class="log-entry {cls}">'
            f'[{entry.get("Timestamp","?")}]  {icon} {entry["API Name"]}  '
            f'→  {entry["Status"]}  |  Code: {entry["Code"]}  |  {entry["Response Time (ms)"]} ms'
            f'</div>',
            unsafe_allow_html=True
        )

    # Download history
    hist_df = pd.DataFrame(st.session_state.history)
    csv_data = hist_df.to_csv(index=False).encode()
    st.download_button("⬇ Download Full History (CSV)", csv_data, "api_health_history.csv", "text/csv")
else:
    st.markdown("<span style='color:#475569;font-size:0.85rem;'>No history yet. Run a check to start logging.</span>", unsafe_allow_html=True)

# ─────────────────────────────────────────────
# AUTO-REFRESH LOOP
# ─────────────────────────────────────────────
if auto_refresh:
    time.sleep(refresh_interval)
    st.rerun()
