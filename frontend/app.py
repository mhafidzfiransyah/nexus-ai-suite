"""
NEXUS AI SUITE — frontend/app.py
Streamlit Entry Point — Multi-Agent Dashboard
Design System: The Synthetic Atmosphere (Dark Navy + Electric Blue)
"""

import streamlit as st

# ─── Page Config ──────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="NEXUS AI SUITE",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={
        "About": "NEXUS AI SUITE v1.0 — Personal AI Multi-Agent Platform",
    },
)

# ─── Custom CSS (Design System: Synthetic Atmosphere) ─────────────────────────

st.markdown("""
<style>
/* ─── Import Fonts ─── */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&family=JetBrains+Mono:wght@400;500;700&display=swap');

/* ─── Color Variables ─── */
:root {
    --bg-primary: #111125;
    --bg-secondary: #1A1A2E;
    --bg-card: #1e1e32;
    --bg-card-high: #28283d;
    --electric-blue: #4F8EF7;
    --primary: #acc7ff;
    --violet: #7C3AED;
    --success: #10B981;
    --warning: #F59E0B;
    --danger: #EF4444;
    --text-primary: #F9FAFB;
    --text-secondary: #9CA3AF;
    --border: rgba(66, 71, 83, 0.15);
}

/* ─── Global ─── */
html, body, [class*="css"] {
    font-family: 'Inter', sans-serif !important;
    background-color: var(--bg-primary) !important;
    color: var(--text-primary) !important;
}

/* ─── Sidebar ─── */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #1A1A2E 0%, #111125 100%) !important;
    border-right: 1px solid var(--border) !important;
    min-width: 260px !important;
}

[data-testid="stSidebar"] .stMarkdown h1,
[data-testid="stSidebar"] .stMarkdown h2,
[data-testid="stSidebar"] .stMarkdown h3 {
    color: var(--electric-blue) !important;
}

/* ─── Cards ─── */
.nexus-card {
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 24px;
    transition: all 0.2s ease;
}

.nexus-card:hover {
    background: var(--bg-card-high);
    border-left: 2px solid var(--electric-blue);
}

/* ─── KPI Cards ─── */
.kpi-card {
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 20px;
    text-align: center;
}

.kpi-value {
    font-family: 'JetBrains Mono', monospace !important;
    font-size: 2rem;
    font-weight: 700;
    color: var(--text-primary);
    margin: 8px 0;
}

.kpi-label {
    font-size: 0.75rem;
    color: var(--text-secondary);
    text-transform: uppercase;
    letter-spacing: 0.05em;
}

.kpi-change-positive { color: var(--success) !important; }
.kpi-change-negative { color: var(--danger) !important; }

/* ─── Chip / Badge ─── */
.agent-chip {
    display: inline-block;
    padding: 4px 12px;
    background: rgba(124, 58, 237, 0.2);
    color: #d2bbff;
    border: 1px solid rgba(124, 58, 237, 0.3);
    border-radius: 24px;
    font-size: 0.7rem;
    font-family: 'JetBrains Mono', monospace;
    text-transform: uppercase;
    letter-spacing: 0.1em;
}

.status-active {
    display: inline-block;
    width: 8px; height: 8px;
    background: var(--success);
    border-radius: 50%;
    animation: pulse 2s infinite;
    margin-right: 6px;
}

@keyframes pulse {
    0%, 100% { opacity: 1; }
    50% { opacity: 0.4; }
}

/* ─── Neural Stream (Agent Log) ─── */
.neural-stream {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.75rem;
    background: #0c0c1f;
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 16px;
    color: #9CA3AF;
    line-height: 1.8;
}

/* ─── Progress Bar Override ─── */
.stProgress > div > div > div > div {
    background: linear-gradient(135deg, #4F8EF7 0%, #acc7ff 100%) !important;
    border-radius: 4px !important;
}

/* ─── Buttons ─── */
.stButton > button {
    background: linear-gradient(135deg, #508ff8 0%, #acc7ff 100%) !important;
    color: #002f68 !important;
    border: none !important;
    border-radius: 24px !important;
    font-weight: 600 !important;
    padding: 10px 28px !important;
    transition: all 0.2s ease !important;
}

.stButton > button:hover {
    transform: translateY(-1px);
    box-shadow: 0 4px 20px rgba(79, 142, 247, 0.4) !important;
}

/* ─── Inputs ─── */
.stTextInput > div > div > input,
.stTextArea > div > div > textarea,
.stSelectbox > div > div > select {
    background: #1a1a2e !important;
    border: 1px solid rgba(66, 71, 83, 0.3) !important;
    border-radius: 8px !important;
    color: var(--text-primary) !important;
}

.stTextInput > div > div > input:focus,
.stTextArea > div > div > textarea:focus {
    border-color: var(--electric-blue) !important;
    box-shadow: 0 0 0 3px rgba(79, 142, 247, 0.15) !important;
}

/* ─── Metric ─── */
[data-testid="stMetric"] {
    background: var(--bg-card) !important;
    border: 1px solid var(--border) !important;
    border-radius: 12px !important;
    padding: 16px !important;
}

/* ─── Tabs ─── */
.stTabs [data-baseweb="tab-list"] {
    background: #1a1a2e !important;
    border-radius: 8px !important;
    padding: 4px !important;
}

.stTabs [data-baseweb="tab"] {
    color: var(--text-secondary) !important;
    border-radius: 6px !important;
}

.stTabs [aria-selected="true"] {
    background: var(--bg-card) !important;
    color: var(--electric-blue) !important;
}

/* ─── Divider ─── */
hr { border-color: var(--border) !important; }

/* ─── Remove Streamlit defaults ─── */
#MainMenu, footer, header { visibility: hidden; }
.block-container { padding-top: 1rem !important; }
</style>
""", unsafe_allow_html=True)


# ─── Authentication ────────────────────────────────────────────────────────────

def check_auth():
    """Simple local authentication."""
    if "authenticated" not in st.session_state:
        st.session_state.authenticated = False

    if not st.session_state.authenticated:
        st.markdown("""
        <div style="text-align: center; padding: 80px 0 40px;">
            <div style="font-size: 3rem; margin-bottom: 16px;">🧠</div>
            <h1 style="font-size: 2.5rem; font-weight: 900; color: #F9FAFB; letter-spacing: -0.02em;">
                NEXUS AI SUITE
            </h1>
            <p style="color: #9CA3AF; margin-bottom: 40px;">Personal AI Multi-Agent Platform</p>
        </div>
        """, unsafe_allow_html=True)

        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            with st.form("login_form"):
                st.markdown("### 🔐 Masuk ke Sistem")
                password = st.text_input("Password", type="password", placeholder="Masukkan password lokal Anda")
                submitted = st.form_submit_button("Masuk", use_container_width=True)

                if submitted:
                    # Cek password dari .env / konfigurasi
                    import os
                    from dotenv import load_dotenv
                    load_dotenv()
                    local_password = os.getenv("LOCAL_PASSWORD", "nexus2024")
                    if password == local_password:
                        st.session_state.authenticated = True
                        st.rerun()
                    else:
                        st.error("❌ Password salah. Cek file .env Anda.")
        return False
    return True


# ─── Sidebar Navigation ───────────────────────────────────────────────────────

def render_sidebar():
    """Render sidebar navigasi agent."""
    with st.sidebar:
        # Header
        st.markdown("""
        <div style="padding: 8px 0 24px;">
            <div style="display: flex; align-items: center; gap: 12px; margin-bottom: 8px;">
                <div style="width:32px;height:32px;border-radius:50%;background:linear-gradient(135deg,#508ff8,#acc7ff);
                            display:flex;align-items:center;justify-content:center;font-size:16px;">🧠</div>
                <div>
                    <div style="font-weight:900;font-size:0.75rem;text-transform:uppercase;letter-spacing:0.1em;color:white;">Sovereign</div>
                    <div style="font-size:0.65rem;color:#9CA3AF;font-family:'JetBrains Mono';">Active Nodes</div>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)

        # Navigation
        pages = {
            "🎓 Academic": "academic",
            "💰 Finance": "finance",
            "📈 Market": "market",
            "🎨 Image / Storyboard": "image",
            "🎬 Video": "video",
        }

        if "current_page" not in st.session_state:
            st.session_state.current_page = "academic"

        st.markdown("**AGENTS**")
        for label, page_id in pages.items():
            is_active = st.session_state.current_page == page_id
            style = "color: #4F8EF7; border-left: 3px solid #4F8EF7; padding-left: 12px;" if is_active else "color: #6B7280; padding-left: 15px;"
            if st.button(label, key=f"nav_{page_id}", use_container_width=True):
                st.session_state.current_page = page_id
                st.rerun()

        st.markdown("---")
        st.markdown("""
        <div style="font-size: 0.7rem; color: #6B7280; text-align: center; padding: 8px 0;">
            <span class="status-active"></span>NEXUS v1.0.0<br>
            <span style="font-family: 'JetBrains Mono';">localhost:8000</span>
        </div>
        """, unsafe_allow_html=True)

        if st.button("🚪 Logout", use_container_width=True):
            st.session_state.authenticated = False
            st.rerun()


# ─── Page Router ──────────────────────────────────────────────────────────────

def main():
    if not check_auth():
        return

    render_sidebar()

    page = st.session_state.get("current_page", "academic")

    # Import dan render halaman yang sesuai
    if page == "academic":
        from frontend.pages.academic_page import render
        render()
    elif page == "finance":
        from frontend.pages.finance_page import render
        render()
    elif page == "market":
        from frontend.pages.market_page import render
        render()
    elif page == "image":
        from frontend.pages.image_page import render
        render()
    elif page == "video":
        from frontend.pages.video_page import render
        render()


if __name__ == "__main__":
    main()
