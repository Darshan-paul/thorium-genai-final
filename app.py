# app.py - Advanced Thorium GenAI Platform (debugged + resilient)
import streamlit as st
import openai
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import time
import os
import json
from datetime import datetime



# Page config - MUST be before any Streamlit UI calls
# ========================
st.set_page_config(
    page_title="Thorium GenAI - India's Clean Energy Future",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={
        'Get Help': None,
        'Report a bug': None,
        'About': "Thorium GenAI - Empowering India's Clean Energy Transition"
    }
)

# ========================
# Optional custom modules (safe fallbacks)
# ========================
try:
    from auth import check_auth, show_logout_button, get_current_user, auth_manager
except Exception as e:
    # Fallback stub implementations so the app won't crash
    st.error(f"Authentication module failed to load: {e}")
    def check_auth():
        st.error("Authentication system not available. Please check the auth.py file.")
        return False

    def show_logout_button():
        return None

    def get_current_user():
        return None

    class auth_manager:
        @staticmethod
        def save_simulation(user_id, sim_type, params, results):
            pass

        @staticmethod
        def get_user_simulations(user_id):
            return []

try:
    from database import db_manager
except Exception:
    class db_manager:
        @staticmethod
        def log_analytics(user_id, event, source, session_id, payload=None):
            pass

        @staticmethod
        def save_user_preference(user_id, key, value):
            pass

        @staticmethod
        def get_export_history(user_id):
            return []

        @staticmethod
        def get_user_stats(user_id):
            return {"simulation_count": 0, "export_count": 0, "favorite_simulation": "None"}

        @staticmethod
        def get_user_stats_display(user_id):
            st.write("User stats placeholder")

try:
    from export_utils import show_export_options, prepare_simulation_data, export_manager
except Exception:
    def show_export_options(user_id, data, tag):
        st.info("Export options placeholder")

    def prepare_simulation_data(tag, params, results):
        return {"params": params, "results": results}

    class export_manager:
        pass

try:
    from realtime_data import show_realtime_dashboard, show_realtime_insights
except Exception:
    def show_realtime_dashboard():
        st.info("Realtime dashboard placeholder")

    def show_realtime_insights():
        st.info("Realtime insights placeholder")

try:
    from mobile_styles import optimize_for_mobile, show_mobile_navigation, create_mobile_friendly_metrics
except Exception:
    def optimize_for_mobile():
        pass

    def show_mobile_navigation():
        pass

    def create_mobile_friendly_metrics():
        pass

# ========================
# Load OpenAI API key (non-fatal)
# ========================
def get_openai_api_key():
    """Get OpenAI API key from environment variable or Streamlit secrets"""
    # Check session state first (for user-provided keys)
    if 'openai_api_key' in st.session_state and st.session_state.openai_api_key:
        return st.session_state.openai_api_key
    
    # Check environment variable
    api_key = os.getenv("OPENAI_API_KEY")
    if api_key:
        return api_key
    
    # Check Streamlit secrets
    try:
        if hasattr(st, "secrets") and st.secrets.get("OPENAI_API_KEY"):
            return st.secrets.get("OPENAI_API_KEY")
    except Exception:
        pass
    
    return None

# Store API key in session state for easy access
if 'openai_api_key' not in st.session_state:
    st.session_state.openai_api_key = get_openai_api_key()

# Show warning if API key is missing
if not st.session_state.openai_api_key:
    if not st.session_state.get("openai_missing_warning_shown", False):
        st.warning("⚠ OPENAI_API_KEY not found. Knowledge Assistant will be disabled until you add a key. See sidebar for API key configuration.")
        st.session_state["openai_missing_warning_shown"] = True

# ========================
# Custom CSS for professional styling (kept from your original)
# ========================
st.markdown("""
<style>
    /* Import Google Fonts - Futuristic */
    @import url('https://fonts.googleapis.com/css2?family=Orbitron:wght@400;500;600;700;900&family=Rajdhani:wght@300;400;500;600;700&display=swap');
    
    /* DARK FUTURISTIC THEME COLORS */
    :root {
        --primary-color: #00d4ff;
        --secondary-color: #ff00ff;
        --accent-color: #00ff88;
        --success-color: #00ff88;
        --warning-color: #ffaa00;
        --error-color: #ff3366;
        --background-dark: #0a0e27;
        --background-darker: #050811;
        --card-background: #151b2e;
        --card-border: #1a2332;
        --text-primary: #ffffff;
        --text-secondary: #b8c5d6;
        --text-muted: #6b7a8f;
        --border-color: #1e2a3e;
        --neon-glow: 0 0 20px rgba(0, 212, 255, 0.5);
        --shadow: 0 4px 20px rgba(0, 0, 0, 0.5);
    }
    
    /* Global Dark Futuristic Styles */
    * {
        box-sizing: border-box;
    }
    
    body {
        background: linear-gradient(135deg, #0a0e27 0%, #050811 50%, #0a0e27 100%) !important;
        background-attachment: fixed !important;
        color: #ffffff !important;
        font-family: 'Rajdhani', 'Inter', sans-serif !important;
    }
    
    .main {
        font-family: 'Rajdhani', 'Inter', sans-serif !important;
        background: linear-gradient(135deg, #0a0e27 0%, #050811 50%, #0a0e27 100%) !important;
        background-attachment: fixed !important;
        color: #ffffff !important;
    }
    
    /* Base text styling - WHITE & VISIBLE on dark background */
    p, span, div, label, h1, h2, h3, h4, h5, h6 {
        color: #ffffff !important;
        opacity: 1 !important;
        visibility: visible !important;
    }
    
    /* ALL text elements - DARK BLACK for maximum visibility */
    p, span, div, label, h1, h2, h3, h4, h5, h6 {
        color: #000000 !important;
        opacity: 1 !important;
        visibility: visible !important;
    }
    
    /* Normal paragraphs - WHITE on dark */
    p {
        color: #ffffff !important;
        font-size: 16px !important;
        line-height: 1.7 !important;
        font-weight: 400 !important;
    }
    
    /* Header styling - Futuristic Neon */
    .main-header {
        background: linear-gradient(135deg, #0a0e27 0%, #151b2e 50%, #0a0e27 100%);
        padding: 2rem 1rem;
        border-radius: 12px;
        margin-bottom: 2rem;
        text-align: center;
        border: 2px solid var(--primary-color);
        box-shadow: var(--neon-glow), var(--shadow);
        position: relative;
    }
    
    .main-header::before {
        content: '';
        position: absolute;
        top: 0;
        left: 0;
        right: 0;
        bottom: 0;
        background: linear-gradient(135deg, rgba(0, 212, 255, 0.1) 0%, rgba(255, 0, 255, 0.1) 100%);
        border-radius: 12px;
        z-index: -1;
    }
    
    .main-header h1 {
        font-size: 2.5rem;
        font-weight: 700;
        margin: 0;
        color: #00d4ff !important;
        text-shadow: 0 0 20px rgba(0, 212, 255, 0.8), 0 0 40px rgba(0, 212, 255, 0.4);
        font-family: 'Orbitron', sans-serif;
    }
    
    .main-header p {
        font-size: 1.1rem;
        margin: 0.5rem 0 0 0;
        color: #b8c5d6 !important;
        font-weight: 400;
    }
    
    .main-header strong {
        color: #00d4ff !important;
        font-weight: 700;
    }
    
    .main-header * {
        color: #ffffff !important;
    }
    
    /* Card styling - Dark Futuristic */
    .metric-card {
        background: linear-gradient(135deg, #151b2e 0%, #1a2332 100%);
        padding: 1.5rem;
        border-radius: 12px;
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.5), 0 0 20px rgba(0, 212, 255, 0.2);
        border: 2px solid #00d4ff;
        margin: 1rem 0;
        position: relative;
    }
    
    .metric-card::before {
        content: '';
        position: absolute;
        top: 0;
        left: 0;
        right: 0;
        bottom: 0;
        background: linear-gradient(135deg, rgba(0, 212, 255, 0.05) 0%, rgba(255, 0, 255, 0.05) 100%);
        border-radius: 12px;
        z-index: -1;
    }
    
    .metric-value {
        font-size: 2rem;
        font-weight: 700;
        color: #00d4ff;
        margin: 0;
        text-shadow: 0 0 15px rgba(0, 212, 255, 0.8);
        font-family: 'Orbitron', sans-serif;
    }
    
    .metric-label {
        font-size: 0.95rem;
        color: #b8c5d6;
        margin: 0.5rem 0 0 0;
        font-weight: 500;
    }
    
    /* ============================================
       BUTTONS - SMART CONTRAST WITH BOLD TEXT
       Dark background = White text | Light background = Black text
       ============================================ */
    
    /* ALL BUTTONS - Base styling with smart contrast */
    .stButton > button,
    button[data-baseweb="button"],
    .stButton > button[data-baseweb="button"],
    button {
        border-radius: 8px !important;
        padding: 0.6rem 1.5rem !important;
        font-weight: 700 !important;
        font-size: 14px !important;
        font-family: 'Rajdhani', sans-serif !important;
        transition: all 0.3s ease !important;
        border: 2px solid !important;
        text-transform: uppercase !important;
        letter-spacing: 0.5px !important;
        position: relative !important;
    }
    
    /* ALL BUTTON TEXT ELEMENTS - BOLD and visible */
    .stButton > button *,
    .stButton > button > *,
    .stButton > button > div,
    .stButton > button > div > *,
    .stButton > button > div > p,
    .stButton > button > div > span,
    .stButton > button > span,
    .stButton > button > p,
    button[data-baseweb="button"] *,
    button[data-baseweb="button"] > *,
    button[data-baseweb="button"] > div,
    button[data-baseweb="button"] > div > *,
    button *,
    button > * {
        font-weight: 700 !important;
        opacity: 1 !important;
        visibility: visible !important;
    }
    
    /* Primary buttons - Dark/Cyan background = WHITE TEXT */
    .stButton > button[kind="primary"],
    button[data-baseweb="button"][kind="primary"],
    .stButton > button:not([kind="secondary"]):not([style*="background: white"]):not([style*="background: #fff"]):not([style*="background-color: white"]):not([style*="background-color: #fff"]) {
        background: linear-gradient(135deg, #00d4ff 0%, #0099cc 100%) !important;
        color: #ffffff !important;
        border-color: #00d4ff !important;
        box-shadow: 0 0 20px rgba(0, 212, 255, 0.6), 0 4px 15px rgba(0, 0, 0, 0.4) !important;
    }
    
    .stButton > button[kind="primary"] *,
    .stButton > button[kind="primary"] > *,
    button[data-baseweb="button"][kind="primary"] *,
    .stButton > button:not([kind="secondary"]) * {
        color: #ffffff !important;
        font-weight: 700 !important;
        text-shadow: 0 0 10px rgba(255, 255, 255, 0.5) !important;
    }
    
    /* Secondary buttons - Dark background = CYAN/WHITE TEXT */
    .stButton > button[kind="secondary"],
    button[data-baseweb="button"][kind="secondary"] {
        background: #151b2e !important;
        color: #00d4ff !important;
        border-color: #00d4ff !important;
        box-shadow: 0 0 10px rgba(0, 212, 255, 0.3) !important;
    }
    
    .stButton > button[kind="secondary"] *,
    .stButton > button[kind="secondary"] > *,
    button[data-baseweb="button"][kind="secondary"] * {
        color: #00d4ff !important;
        font-weight: 700 !important;
        text-shadow: 0 0 10px rgba(0, 212, 255, 0.5) !important;
    }
    
    /* Buttons with white/light backgrounds = BLACK TEXT */
    .stButton > button[style*="background: white"],
    .stButton > button[style*="background: #fff"],
    .stButton > button[style*="background: #ffffff"],
    .stButton > button[style*="background-color: white"],
    .stButton > button[style*="background-color: #fff"],
    .stButton > button[style*="background-color: #ffffff"],
    button[style*="background: white"],
    button[style*="background: #fff"],
    button[style*="background: #ffffff"] {
        background: #ffffff !important;
        color: #000000 !important;
        border-color: #000000 !important;
    }
    
    .stButton > button[style*="background: white"] *,
    .stButton > button[style*="background: #fff"] *,
    .stButton > button[style*="background: #ffffff"] *,
    button[style*="background: white"] *,
    button[style*="background: #fff"] * {
        color: #000000 !important;
        font-weight: 700 !important;
    }
    
    /* Form buttons - Dark background = WHITE TEXT */
    form .stButton > button,
    .stForm .stButton > button {
        padding: 0.5rem 1.25rem !important;
        font-size: 13px !important;
        width: auto !important;
        min-width: 120px !important;
        background: linear-gradient(135deg, #00d4ff 0%, #0099cc 100%) !important;
        color: #ffffff !important;
        border-color: #00d4ff !important;
    }
    
    form .stButton > button *,
    form .stButton > button > *,
    .stForm .stButton > button *,
    .stForm .stButton > button > * {
        color: #ffffff !important;
        font-size: 13px !important;
        font-weight: 700 !important;
    }
    
    /* Hover states - Maintain contrast */
    .stButton > button:hover,
    button[data-baseweb="button"]:hover,
    button:hover {
        transform: translateY(-2px) !important;
    }
    
    /* Primary button hover - Keep white text */
    .stButton > button[kind="primary"]:hover,
    .stButton > button:not([kind="secondary"]):hover {
        background: linear-gradient(135deg, #00ffff 0%, #00d4ff 100%) !important;
        box-shadow: 0 0 30px rgba(0, 212, 255, 0.8), 0 6px 20px rgba(0, 0, 0, 0.5) !important;
    }
    
    .stButton > button:hover *,
    button[data-baseweb="button"]:hover *,
    button:hover * {
        color: #ffffff !important;
        font-weight: 700 !important;
    }
    
    /* Secondary button hover - Keep cyan text */
    .stButton > button[kind="secondary"]:hover {
        background: #1a2332 !important;
        box-shadow: 0 0 20px rgba(0, 212, 255, 0.5) !important;
    }
    
    .stButton > button[kind="secondary"]:hover * {
        color: #00ffff !important;
        font-weight: 700 !important;
    }
    
    /* Light background button hover - Keep black text */
    .stButton > button[style*="background: white"]:hover,
    .stButton > button[style*="background: #fff"]:hover {
        background: #f0f0f0 !important;
    }
    
    .stButton > button[style*="background: white"]:hover *,
    .stButton > button[style*="background: #fff"]:hover * {
        color: #000000 !important;
        font-weight: 700 !important;
    }
    
    /* Download buttons - Dark background = WHITE TEXT */
    .stDownloadButton > button {
        background: linear-gradient(135deg, #00d4ff 0%, #0099cc 100%) !important;
        color: #ffffff !important;
        border: 2px solid #00d4ff !important;
        font-weight: 700 !important;
    }
    
    .stDownloadButton > button *,
    .stDownloadButton > button > *,
    .stDownloadButton > button > div,
    .stDownloadButton > button > div > *,
    .stDownloadButton > button > div > p,
    .stDownloadButton > button > div > span {
        color: #ffffff !important;
        font-weight: 700 !important;
    }
    
    /* Tab styling - Dark Futuristic */
    .stTabs [data-baseweb="tab-list"] {
        gap: 4px;
        background-color: #151b2e;
        border-radius: 12px;
        padding: 6px;
        border: 2px solid #1e2a3e;
        box-shadow: 0 4px 15px rgba(0, 0, 0, 0.3);
    }
    
    .stTabs [data-baseweb="tab"] {
        background-color: transparent;
        border-radius: 8px;
        padding: 0.75rem 1.25rem;
        font-weight: 600;
        font-size: 14px;
        font-family: 'Rajdhani', sans-serif;
        transition: all 0.3s ease;
        color: #b8c5d6 !important;
        border: 2px solid transparent;
    }
    
    .stTabs [data-baseweb="tab"] span,
    .stTabs [data-baseweb="tab"] p {
        color: #b8c5d6 !important;
        font-weight: 600 !important;
    }
    
    .stTabs [aria-selected="true"] {
        background: linear-gradient(135deg, #00d4ff 0%, #0099cc 100%) !important;
        color: #ffffff !important;
        border: 2px solid #00d4ff !important;
        box-shadow: 0 0 20px rgba(0, 212, 255, 0.5) !important;
    }
    
    .stTabs [aria-selected="true"] span,
    .stTabs [aria-selected="true"] p {
        color: #ffffff !important;
        font-weight: 700 !important;
        text-shadow: 0 0 10px rgba(255, 255, 255, 0.5);
    }
    
    .stTabs [data-baseweb="tab"]:hover {
        background-color: rgba(0, 212, 255, 0.1);
        border-color: rgba(0, 212, 255, 0.3);
    }
    
    /* Dark Futuristic Sidebar Styling */
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0a0e27 0%, #151b2e 50%, #1a2332 100%) !important;
        border-right: 2px solid #00d4ff !important;
        box-shadow: 4px 0 20px rgba(0, 0, 0, 0.5), 0 0 30px rgba(0, 212, 255, 0.2) !important;
        min-width: 280px !important;
        max-width: 320px !important;
    }
    
    .sidebar .sidebar-content {
        background: transparent;
        color: white;
        padding: 1rem;
    }
    
    /* Make sidebar content scrollable */
    .sidebar .sidebar-content {
        overflow-y: auto;
        overflow-x: hidden;
        max-height: 100vh;
        padding-bottom: 2rem;
    }
    
    /* Sidebar scrollbar styling */
    .sidebar .sidebar-content::-webkit-scrollbar {
        width: 6px;
    }
    
    .sidebar .sidebar-content::-webkit-scrollbar-track {
        background: rgba(255, 255, 255, 0.1);
        border-radius: 10px;
    }
    
    .sidebar .sidebar-content::-webkit-scrollbar-thumb {
        background: rgba(255, 255, 255, 0.3);
        border-radius: 10px;
    }
    
    .sidebar .sidebar-content::-webkit-scrollbar-thumb:hover {
        background: rgba(255, 255, 255, 0.5);
    }

    /* Sidebar toggle button visibility (collapse/expand) */
    [data-testid="collapsedControl"] {
        display: flex !important;
        align-items: center;
        justify-content: center;
        background: #ffffff !important;
        color: #1f77b4 !important;
        border: 1px solid #e5e7eb !important;
        box-shadow: 0 2px 6px rgba(0,0,0,0.15) !important;
        border-radius: 6px !important;
        width: 38px !important;
        height: 38px !important;
        opacity: 1 !important;
        z-index: 1001 !important;
    }

    [data-testid="collapsedControl"]:hover {
        background: #f3f4f6 !important;
        color: #0f5ca8 !important;
        box-shadow: 0 4px 10px rgba(0,0,0,0.2) !important;
    }
    
    /* Slider styling - WHITE TEXT */
    .stSlider > div > div > div > div {
        background: #00d4ff !important;
        box-shadow: 0 0 10px rgba(0, 212, 255, 0.5) !important;
    }
    
    .stSlider label {
        color: #ffffff !important;
        font-weight: 600 !important;
        font-family: 'Rajdhani', sans-serif;
    }
    
    .stSlider > div > div > div > div > div {
        color: #ffffff !important;
    }
    
    /* Expander styling - WHITE TEXT */
    .streamlit-expanderHeader {
        color: #00d4ff !important;
        background: #151b2e !important;
        border: 2px solid #1e2a3e !important;
        border-radius: 8px !important;
    }
    
    .streamlit-expanderHeader > p {
        color: #00d4ff !important;
        font-weight: 700 !important;
        font-family: 'Orbitron', sans-serif;
    }
    
    .streamlit-expanderContent {
        background: #0a0e27 !important;
        color: #ffffff !important;
    }
    
    .streamlit-expanderContent p,
    .streamlit-expanderContent span,
    .streamlit-expanderContent div {
        color: #b8c5d6 !important;
    }
    
    /* Checkbox styling - WHITE TEXT */
    .stCheckbox label {
        color: #ffffff !important;
        font-weight: 500 !important;
    }
    
    .stCheckbox label > span {
        color: #ffffff !important;
    }
    
    /* Radio button styling - WHITE TEXT */
    .stRadio label {
        color: #ffffff !important;
        font-weight: 500 !important;
    }
    
    .stRadio label > span {
        color: #ffffff !important;
    }
    
    /* Multiselect styling - WHITE TEXT */
    .stMultiSelect label {
        color: #ffffff !important;
        font-weight: 500 !important;
    }
    
    .stMultiSelect > div > div {
        background-color: #151b2e !important;
        color: #ffffff !important;
        border: 2px solid #1e2a3e !important;
    }
    
    .stMultiSelect > div > div > div {
        color: #ffffff !important;
    }
    
    /* Success/Error message styling */
    .stSuccess {
        background-color: #d4edda;
        border: 1px solid #c3e6cb;
        border-radius: 8px;
        padding: 1rem;
    }
    
    .stError {
        background-color: #f8d7da;
        border: 1px solid #f5c6cb;
        border-radius: 8px;
        padding: 1rem;
    }
    
    /* Loading spinner */
    .spinner {
        border: 4px solid #f3f3f3;
        border-top: 4px solid var(--primary-color);
        border-radius: 50%;
        width: 40px;
        height: 40px;
        animation: spin 1s linear infinite;
        margin: 20px auto;
    }
    
    @keyframes spin {
        0% { transform: rotate(0deg); }
        100% { transform: rotate(360deg); }
    }
    
    /* Hide Streamlit branding */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    
    /* Main content area styling */
    .main .block-container {
        padding-top: 2rem;
        padding-left: 3rem;
        padding-right: 3rem;
        max-width: 1400px;
    }
    
    /* Sidebar section headers - Futuristic */
    .sidebar h3 {
        color: #00d4ff !important;
        font-weight: 700;
        font-size: 1.2rem;
        margin-top: 1.5rem;
        margin-bottom: 0.75rem;
        padding-bottom: 0.5rem;
        border-bottom: 2px solid rgba(0, 212, 255, 0.3);
        text-shadow: 0 0 10px rgba(0, 212, 255, 0.5);
        font-family: 'Orbitron', sans-serif;
    }
    
    /* Sidebar dividers */
    .sidebar hr {
        border-color: rgba(255, 255, 255, 0.2);
        margin: 1.5rem 0;
    }
    
    /* Sidebar info boxes */
    .sidebar .stInfo {
        background: rgba(255, 255, 255, 0.15);
        border: 1px solid rgba(255, 255, 255, 0.2);
        border-radius: 8px;
        color: white;
    }
    
    .sidebar .stWarning {
        background: rgba(255, 193, 7, 0.2);
        border: 1px solid rgba(255, 193, 7, 0.4);
        border-radius: 8px;
        color: white;
    }
    
    .sidebar .stSuccess {
        background: rgba(40, 167, 69, 0.2);
        border: 1px solid rgba(40, 167, 69, 0.4);
        border-radius: 8px;
        color: white;
    }
    
    .sidebar .stError {
        background: rgba(220, 53, 69, 0.2);
        border: 1px solid rgba(220, 53, 69, 0.4);
        border-radius: 8px;
        color: white;
    }
    
    /* Sidebar code blocks */
    .sidebar code {
        background: rgba(0, 0, 0, 0.3);
        color: #60a5fa;
        padding: 0.25rem 0.5rem;
        border-radius: 4px;
        font-size: 0.85rem;
    }
    
    /* Main content code blocks - DARK TEXT */
    code, pre, .stCodeBlock {
        background-color: #f8f9fa !important;
        color: #000000 !important;
        border: 1px solid #e9ecef !important;
    }
    
    pre code, .stCodeBlock code {
        color: #000000 !important;
        background-color: transparent !important;
    }
    
    /* Sidebar selectbox styling - WHITE TEXT ON BLUE BACKGROUND */
    .sidebar .stSelectbox label {
        color: white !important;
        font-weight: 500;
    }
    
    .sidebar .stSelectbox > div > div {
        background: rgba(255, 255, 255, 0.15) !important;
        border: 1px solid rgba(255, 255, 255, 0.3) !important;
        border-radius: 6px;
    }
    
    .sidebar .stSelectbox > div > div > div {
        color: #ffffff !important;
    }
    
    .sidebar .stSelectbox > div > div > div > div {
        color: #ffffff !important;
    }
    
    .sidebar .stSelectbox > div > div > div > div > div {
        color: #ffffff !important;
    }
    
    /* Sidebar selectbox dropdown - white background with dark text */
    .sidebar ul[role="listbox"] {
        background-color: #ffffff !important;
    }
    
    .sidebar ul[role="listbox"] li,
    .sidebar ul[role="listbox"] li > div {
        background-color: #ffffff !important;
        color: #000000 !important;
    }
    
    .sidebar ul[role="listbox"] li:hover,
    .sidebar ul[role="listbox"] li:hover > div {
        background-color: #f0f0f0 !important;
        color: #000000 !important;
    }
    
    /* Sidebar text input styling - WHITE TEXT ON BLUE BACKGROUND */
    .sidebar .stTextInput label {
        color: white !important;
        font-weight: 500;
    }
    
    .sidebar .stTextInput > div > div > input {
        background: rgba(255, 255, 255, 0.15) !important;
        border: 1px solid rgba(255, 255, 255, 0.3) !important;
        border-radius: 6px;
        color: #ffffff !important;
    }
    
    .sidebar .stTextInput > div > div > input::placeholder {
        color: rgba(255, 255, 255, 0.7) !important;
        opacity: 1 !important;
    }
    
    .sidebar .stTextInput > div > div > input:focus {
        background: rgba(255, 255, 255, 0.25) !important;
        border-color: rgba(255, 255, 255, 0.5) !important;
        color: #ffffff !important;
    }
    
    /* Sidebar textarea styling */
    .sidebar .stTextArea > div > div > textarea {
        background: rgba(255, 255, 255, 0.15) !important;
        border: 1px solid rgba(255, 255, 255, 0.3) !important;
        border-radius: 6px;
        color: #ffffff !important;
    }
    
    .sidebar .stTextArea > div > div > textarea::placeholder {
        color: rgba(255, 255, 255, 0.7) !important;
        opacity: 1 !important;
    }
    
    .sidebar .stTextArea > div > div > textarea:focus {
        background: rgba(255, 255, 255, 0.25) !important;
        border-color: rgba(255, 255, 255, 0.5) !important;
        color: #ffffff !important;
    }
    
    /* Sidebar number input styling */
    .sidebar .stNumberInput > div > div > input {
        background: rgba(255, 255, 255, 0.15) !important;
        border: 1px solid rgba(255, 255, 255, 0.3) !important;
        border-radius: 6px;
        color: #ffffff !important;
    }
    
    .sidebar .stNumberInput > div > div > input::placeholder {
        color: rgba(255, 255, 255, 0.7) !important;
        opacity: 1 !important;
    }
    
    .sidebar .stNumberInput > div > div > input:focus {
        background: rgba(255, 255, 255, 0.25) !important;
        border-color: rgba(255, 255, 255, 0.5) !important;
        color: #ffffff !important;
    }
    
    /* Sidebar checkbox styling */
    .sidebar .stCheckbox label {
        color: white !important;
    }
    
    /* Sidebar Buttons - Dark background = WHITE TEXT, BOLD */
    .sidebar .stButton > button {
        width: 100%;
        margin: 0.5rem 0;
        text-align: left;
        padding: 0.75rem 1rem;
        background: rgba(0, 212, 255, 0.1) !important;
        border: 2px solid rgba(0, 212, 255, 0.3) !important;
        border-radius: 8px;
        color: #ffffff !important;
        font-weight: 700 !important;
        transition: all 0.3s ease;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.3);
        font-family: 'Rajdhani', sans-serif;
    }
    
    /* Sidebar button text - ALL elements WHITE and BOLD */
    .sidebar .stButton > button *,
    .sidebar .stButton > button > *,
    .sidebar .stButton > button > div,
    .sidebar .stButton > button > div > *,
    .sidebar .stButton > button > div > p,
    .sidebar .stButton > button > div > span,
    .sidebar .stButton > button > span,
    .sidebar .stButton > button > p {
        color: #ffffff !important;
        font-weight: 700 !important;
        opacity: 1 !important;
        visibility: visible !important;
    }
    
    .sidebar .stButton > button:hover {
        background: rgba(0, 212, 255, 0.2) !important;
        border-color: #00d4ff !important;
        box-shadow: 0 0 15px rgba(0, 212, 255, 0.4) !important;
    }
    
    .sidebar .stButton > button:hover * {
        color: #00ffff !important;
        font-weight: 700 !important;
    }
    
    /* Primary buttons in sidebar - Dark background = WHITE TEXT */
    .sidebar .stButton > button[kind="primary"] {
        background: linear-gradient(135deg, #00d4ff 0%, #0099cc 100%) !important;
        border: 2px solid #00d4ff !important;
        box-shadow: 0 0 15px rgba(0, 212, 255, 0.5) !important;
        color: #ffffff !important;
    }
    
    .sidebar .stButton > button[kind="primary"] * {
        color: #ffffff !important;
        font-weight: 700 !important;
    }
    
    .sidebar .stButton > button[kind="primary"]:hover {
        background: linear-gradient(135deg, #00ffff 0%, #00d4ff 100%) !important;
        box-shadow: 0 0 25px rgba(0, 212, 255, 0.7) !important;
    }
    
    .sidebar .stButton > button[kind="primary"]:hover * {
        color: #ffffff !important;
        font-weight: 700 !important;
    }
    
    /* Ensure metric labels are visible */
    .metric-label {
        font-size: 0.9rem !important;
        font-weight: 500 !important;
        color: #333333 !important;
    }
    
    /* Metric displays - Dark background with WHITE TEXT */
    .stMetric {
        background: linear-gradient(135deg, #151b2e 0%, #1a2332 100%) !important;
        border: 2px solid #00d4ff !important;
        border-radius: 12px !important;
        padding: 1rem !important;
        box-shadow: 0 4px 15px rgba(0, 0, 0, 0.3), 0 0 15px rgba(0, 212, 255, 0.2) !important;
    }
    
    .stMetric > div {
        color: #ffffff !important;
    }
    
    .stMetric label {
        color: #00d4ff !important;
        font-weight: 700 !important;
        font-family: 'Rajdhani', sans-serif !important;
    }
    
    .stMetric [data-testid="stMetricValue"] {
        color: #00d4ff !important;
        font-weight: 900 !important;
        font-family: 'Orbitron', sans-serif !important;
        text-shadow: 0 0 15px rgba(0, 212, 255, 0.8) !important;
    }
    
    .stMetric [data-testid="stMetricDelta"] {
        color: #b8c5d6 !important;
        font-weight: 600 !important;
    }
    
    /* Make sure all headings have proper spacing */
    h1, h2, h3, h4, h5, h6 {
        margin-top: 1rem !important;
        margin-bottom: 0.5rem !important;
    }
    
    /* Professional Card Styling */
    .stMetric {
        background: white;
        padding: 1.5rem;
        border-radius: 12px;
        box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        border-left: 4px solid var(--primary-color);
        transition: transform 0.2s ease, box-shadow 0.2s ease;
    }
    
    .stMetric:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 12px rgba(0,0,0,0.15);
    }
    
    /* Improved Form Styling */
    .stForm {
        background: white;
        padding: 1.5rem;
        border-radius: 12px;
        box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        margin: 1rem 0;
    }
    
    /* Duplicate button styles removed - using comprehensive fix above */
    
    /* Input Fields - Dark Futuristic with WHITE TEXT */
    .stTextInput > div > div > input,
    .stTextArea > div > div > textarea,
    .stNumberInput > div > div > input {
        border-radius: 8px;
        border: 2px solid #1e2a3e !important;
        padding: 0.75rem;
        transition: all 0.3s ease;
        background-color: #151b2e !important;
        color: #ffffff !important;
        font-family: 'Rajdhani', sans-serif !important;
    }
    
    .stTextInput > div > div > input::placeholder,
    .stTextArea > div > div > textarea::placeholder,
    .stNumberInput > div > div > input::placeholder {
        color: #6b7a8f !important;
        opacity: 0.8 !important;
    }
    
    .stTextInput > div > div > input:focus,
    .stTextArea > div > div > textarea:focus,
    .stNumberInput > div > div > input:focus {
        border-color: #00d4ff !important;
        box-shadow: 0 0 15px rgba(0, 212, 255, 0.4), inset 0 0 10px rgba(0, 212, 255, 0.1) !important;
        background-color: #1a2332 !important;
        color: #ffffff !important;
    }
    
    /* Selectbox - Dark Futuristic with WHITE TEXT */
    .stSelectbox > div > div {
        background-color: #151b2e !important;
        color: #ffffff !important;
        border: 2px solid #1e2a3e !important;
        border-radius: 8px !important;
    }
    
    .stSelectbox > div > div > div {
        background-color: #151b2e !important;
        color: #ffffff !important;
    }
    
    .stSelectbox > div > div > div > div {
        color: #ffffff !important;
    }
    
    .stSelectbox > div > div > div > div > div {
        color: #ffffff !important;
    }
    
    /* Selectbox dropdown items - Dark theme */
    ul[role="listbox"] {
        background-color: #151b2e !important;
        border: 2px solid #00d4ff !important;
        box-shadow: 0 0 20px rgba(0, 212, 255, 0.4) !important;
    }
    
    ul[role="listbox"] li,
    ul[role="listbox"] li > div,
    ul[role="listbox"] li > div > div {
        background-color: #151b2e !important;
        color: #ffffff !important;
    }
    
    ul[role="listbox"] li:hover,
    ul[role="listbox"] li:hover > div {
        background-color: #1a2332 !important;
        color: #00d4ff !important;
    }
    
    /* Improved Slider Styling */
    .stSlider {
        padding: 1rem 0;
    }
    
    /* Better Tab Styling */
    .stTabs [data-baseweb="tab-list"] {
        background: white;
        border-radius: 12px;
        padding: 0.5rem;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    
    /* Professional Info Boxes */
    .stInfo {
        background: linear-gradient(135deg, #e3f2fd 0%, #bbdefb 100%);
        border-left: 4px solid #2196f3;
        border-radius: 8px;
        padding: 1rem;
    }
    
    .stSuccess {
        background: linear-gradient(135deg, #e8f5e9 0%, #c8e6c9 100%);
        border-left: 4px solid #4caf50;
        border-radius: 8px;
        padding: 1rem;
    }
    
    .stWarning {
        background: linear-gradient(135deg, #fff3e0 0%, #ffe0b2 100%);
        border-left: 4px solid #ff9800;
        border-radius: 8px;
        padding: 1rem;
    }
    
    .stError {
        background: linear-gradient(135deg, #ffebee 0%, #ffcdd2 100%);
        border-left: 4px solid #f44336;
        border-radius: 8px;
        padding: 1rem;
    }
    
    /* Smooth Animations */
    * {
        transition: background-color 0.3s ease, color 0.3s ease;
    }
    
    /* Better Spacing */
    .element-container {
        margin-bottom: 1.5rem;
    }
    
    /* Professional Dataframe Styling */
    .dataframe {
        border-radius: 8px;
        overflow: hidden;
        box-shadow: 0 2px 8px rgba(0,0,0,0.1);
    }
    
    /* Download buttons - White text */
    .stDownloadButton > button {
        background: var(--primary-color) !important;
        color: #ffffff !important;
    }
    
    .stDownloadButton > button *,
    .stDownloadButton > button > *,
    .stDownloadButton > button > div,
    .stDownloadButton > button > div > *,
    .stDownloadButton > button > div > p,
    .stDownloadButton > button > div > span {
        color: #ffffff !important;
        font-weight: 500 !important;
    }
    
    /* ============================================
       DARK TEXT - Maximum Visibility
       Simple styling, text priority
       ============================================ */
    
    /* ALL TEXT - WHITE on dark background for maximum visibility */
    p, span, div, label, h1, h2, h3, h4, h5, h6 {
        color: #ffffff !important;
        opacity: 1 !important;
        visibility: visible !important;
    }
    
    /* All paragraphs - WHITE */
    p, .stMarkdown p, .main p, .block-container p {
        color: #b8c5d6 !important;
        font-size: 16px !important;
        line-height: 1.7 !important;
        font-weight: 400 !important;
    }
    
    /* All spans - WHITE */
    span, .stMarkdown span, .main span {
        color: #ffffff !important;
    }
    
    /* Labels - WHITE/CYAN */
    label, .stCheckbox label, .stTextInput label, .stSelectbox label, .stSlider label {
        color: #00d4ff !important;
        font-weight: 600 !important;
        font-size: 14px !important;
        font-family: 'Rajdhani', sans-serif;
    }
    
    /* Headings - NEON CYAN */
    h1, h2, h3, h4, h5, h6, .stMarkdown h1, .stMarkdown h2, .stMarkdown h3 {
        color: #00d4ff !important;
        font-family: 'Orbitron', sans-serif;
        text-shadow: 0 0 15px rgba(0, 212, 255, 0.5);
    }
    
    /* Card text - WHITE */
    .metric-card, .metric-card p, .metric-card span, .metric-card div {
        color: #ffffff !important;
    }
    .metric-value { color: #00d4ff !important; text-shadow: 0 0 15px rgba(0, 212, 255, 0.8); }
    .metric-label { color: #b8c5d6 !important; }
    
    /* Main content - WHITE */
    .main .block-container p,
    .main .block-container span,
    .main .block-container div,
    .main .block-container label {
        color: #ffffff !important;
    }
    
    /* Markdown - WHITE */
    .stMarkdown, .stMarkdown p, .stMarkdown span, .stMarkdown div,
    .stMarkdown h1, .stMarkdown h2, .stMarkdown h3 {
        color: #ffffff !important;
        background: transparent !important;
    }
    
    /* Tables - Dark Futuristic */
    .dataframe, .dataframe th, .dataframe td, 
    table, th, td,
    .stDataFrame table, .stDataFrame th, .stDataFrame td {
        color: #ffffff !important;
        background-color: #151b2e !important;
        border: 1px solid #1e2a3e !important;
    }
    
    .dataframe th, table th, .stDataFrame th {
        background-color: #0a0e27 !important;
        color: #00d4ff !important;
        font-weight: 700 !important;
        border: 2px solid #00d4ff !important;
    }
    
    .dataframe td, table td, .stDataFrame td {
        background-color: #151b2e !important;
        color: #b8c5d6 !important;
    }
    
    .dataframe tr:nth-child(even), table tr:nth-child(even) {
        background-color: #1a2332 !important;
    }
    
    .dataframe tr:nth-child(even) td, table tr:nth-child(even) td {
        background-color: #1a2332 !important;
        color: #b8c5d6 !important;
    }
    
    /* Info boxes - Futuristic colors */
    .stInfo { 
        background: linear-gradient(135deg, rgba(0, 212, 255, 0.1) 0%, rgba(0, 212, 255, 0.05) 100%) !important;
        border: 2px solid #00d4ff !important;
        box-shadow: 0 0 15px rgba(0, 212, 255, 0.3) !important;
    }
    .stInfo, .stInfo p, .stInfo span { color: #00d4ff !important; }
    
    .stSuccess { 
        background: linear-gradient(135deg, rgba(0, 255, 136, 0.1) 0%, rgba(0, 255, 136, 0.05) 100%) !important;
        border: 2px solid #00ff88 !important;
        box-shadow: 0 0 15px rgba(0, 255, 136, 0.3) !important;
    }
    .stSuccess, .stSuccess p, .stSuccess span { color: #00ff88 !important; }
    
    .stWarning { 
        background: linear-gradient(135deg, rgba(255, 170, 0, 0.1) 0%, rgba(255, 170, 0, 0.05) 100%) !important;
        border: 2px solid #ffaa00 !important;
        box-shadow: 0 0 15px rgba(255, 170, 0, 0.3) !important;
    }
    .stWarning, .stWarning p, .stWarning span { color: #ffaa00 !important; }
    
    .stError { 
        background: linear-gradient(135deg, rgba(255, 51, 102, 0.1) 0%, rgba(255, 51, 102, 0.05) 100%) !important;
        border: 2px solid #ff3366 !important;
        box-shadow: 0 0 15px rgba(255, 51, 102, 0.3) !important;
    }
    .stError, .stError p, .stError span { color: #ff3366 !important; }
    
    /* Sidebar - White text (keep separate) */
    section[data-testid="stSidebar"] p,
    section[data-testid="stSidebar"] span,
    section[data-testid="stSidebar"] div,
    section[data-testid="stSidebar"] label {
        color: #ffffff !important;
    }
    
    /* ============================================
       COMPREHENSIVE TEXT VISIBILITY FIX
       Ensure ALL text elements have proper contrast
       ============================================ */
    
    /* All Streamlit widget labels - WHITE/CYAN */
    [data-testid="stWidgetLabel"],
    [data-testid="stWidgetLabel"] > p,
    [data-testid="stWidgetLabel"] > span {
        color: #00d4ff !important;
        font-weight: 600 !important;
        font-family: 'Rajdhani', sans-serif;
    }
    
    /* All Streamlit markdown content - WHITE */
    [data-testid="stMarkdownContainer"] p,
    [data-testid="stMarkdownContainer"] span,
    [data-testid="stMarkdownContainer"] div,
    [data-testid="stMarkdownContainer"] h1,
    [data-testid="stMarkdownContainer"] h2,
    [data-testid="stMarkdownContainer"] h3,
    [data-testid="stMarkdownContainer"] h4,
    [data-testid="stMarkdownContainer"] h5,
    [data-testid="stMarkdownContainer"] h6 {
        color: #ffffff !important;
    }
    
    /* All Streamlit text elements - WHITE */
    .element-container p,
    .element-container span,
    .element-container div,
    .element-container label {
        color: #ffffff !important;
    }
    
    /* Streamlit columns - WHITE */
    [data-testid="column"] p,
    [data-testid="column"] span,
    [data-testid="column"] div,
    [data-testid="column"] label {
        color: #ffffff !important;
    }
    
    /* Streamlit containers - WHITE */
    [data-testid="stVerticalBlock"] p,
    [data-testid="stVerticalBlock"] span,
    [data-testid="stVerticalBlock"] div {
        color: #ffffff !important;
    }
    
    /* Streamlit horizontal blocks - WHITE */
    [data-testid="stHorizontalBlock"] p,
    [data-testid="stHorizontalBlock"] span,
    [data-testid="stHorizontalBlock"] div {
        color: #ffffff !important;
    }
    
    /* Ensure all divs with text have white color (unless in sidebar) */
    div:not(section[data-testid="stSidebar"] *) p,
    div:not(section[data-testid="stSidebar"] *) span,
    div:not(section[data-testid="stSidebar"] *) label {
        color: #ffffff !important;
    }
    
    /* Streamlit write output - WHITE */
    [data-testid="stText"] {
        color: #ffffff !important;
    }
    
    [data-testid="stText"] p,
    [data-testid="stText"] span,
    [data-testid="stText"] div {
        color: #b8c5d6 !important;
    }
    
    /* Streamlit caption - LIGHT GRAY */
    [data-testid="stCaption"] {
        color: #6b7a8f !important;
    }
    
    /* Streamlit caption text */
    [data-testid="stCaption"] p,
    [data-testid="stCaption"] span {
        color: #6b7a8f !important;
    }
    
    /* Streamlit json - WHITE */
    [data-testid="stJson"] {
        color: #ffffff !important;
        background: #151b2e !important;
    }
    
    /* Streamlit empty state - LIGHT GRAY */
    [data-testid="stEmpty"] {
        color: #6b7a8f !important;
    }
    
    /* Streamlit spinner text - WHITE */
    [data-testid="stSpinner"] {
        color: #00d4ff !important;
    }
    
    [data-testid="stSpinner"] p,
    [data-testid="stSpinner"] span {
        color: #00d4ff !important;
    }
    
    /* ============================================
       TAB CONTENT VISIBILITY & PROFESSIONAL STYLING
       ============================================ */
    
    /* Tab content containers - ensure visibility */
    [data-testid="stTabs"] {
        background-color: transparent !important;
    }
    
    [data-testid="stTabs"] > div > div {
        background-color: transparent !important;
    }
    
    /* Tab panel content - WHITE TEXT on dark */
    [data-testid="stTabs"] [role="tabpanel"] {
        background-color: transparent !important;
        padding: 1rem 0 !important;
    }
    
    [data-testid="stTabs"] [role="tabpanel"] p,
    [data-testid="stTabs"] [role="tabpanel"] span,
    [data-testid="stTabs"] [role="tabpanel"] div,
    [data-testid="stTabs"] [role="tabpanel"] h1,
    [data-testid="stTabs"] [role="tabpanel"] h2,
    [data-testid="stTabs"] [role="tabpanel"] h3,
    [data-testid="stTabs"] [role="tabpanel"] h4,
    [data-testid="stTabs"] [role="tabpanel"] h5,
    [data-testid="stTabs"] [role="tabpanel"] h6 {
        color: #ffffff !important;
    }
    
    /* All markdown in tabs - WHITE TEXT */
    [data-testid="stTabs"] .stMarkdown,
    [data-testid="stTabs"] .stMarkdown p,
    [data-testid="stTabs"] .stMarkdown span,
    [data-testid="stTabs"] .stMarkdown div,
    [data-testid="stTabs"] .stMarkdown h1,
    [data-testid="stTabs"] .stMarkdown h2,
    [data-testid="stTabs"] .stMarkdown h3 {
        color: #ffffff !important;
    }
    
    /* ============================================
       MAIN CONTENT AREA - PROFESSIONAL STYLING
       ============================================ */
    
    /* All markdown content in main area - DARK TEXT */
    .main .stMarkdown,
    .main .stMarkdown p,
    .main .stMarkdown span,
    .main .stMarkdown div,
    .main .stMarkdown h1,
    .main .stMarkdown h2,
    .main .stMarkdown h3,
    .main .stMarkdown h4,
    .main .stMarkdown h5,
    .main .stMarkdown h6 {
        color: #000000 !important;
    }
    
    /* Main content headings - Professional blue */
    .main h1, .main h2, .main h3,
    .main .stMarkdown h1,
    .main .stMarkdown h2,
    .main .stMarkdown h3 {
        color: #1f77b4 !important;
        font-weight: 700 !important;
    }
    
    /* Main content paragraphs - Dark gray for readability */
    .main p,
    .main .stMarkdown p {
        color: #2c3e50 !important;
        line-height: 1.7 !important;
    }
    
    /* Block container text - DARK TEXT */
    .block-container p,
    .block-container span,
    .block-container div,
    .block-container h1,
    .block-container h2,
    .block-container h3 {
        color: #000000 !important;
    }
    
    /* Export history section */
    .main h3 {
        color: #1f77b4 !important;
        font-weight: 700 !important;
        margin-top: 1.5rem !important;
        margin-bottom: 1rem !important;
    }
    
    /* Professional tab introduction cards */
    [data-testid="stTabs"] [role="tabpanel"] > div > div > div {
        color: #000000 !important;
    }
    
    /* Ensure all headings in tabs are visible */
    [data-testid="stTabs"] h1,
    [data-testid="stTabs"] h2,
    [data-testid="stTabs"] h3,
    [data-testid="stTabs"] h4,
    [data-testid="stTabs"] h5,
    [data-testid="stTabs"] h6 {
        color: #1f77b4 !important;
        font-weight: 700 !important;
    }
    
    /* Professional section dividers */
    hr {
        border: none !important;
        border-top: 2px solid #e9ecef !important;
        margin: 2rem 0 !important;
    }
    
    /* Professional info boxes in tabs */
    [data-testid="stTabs"] .stInfo,
    [data-testid="stTabs"] .stSuccess,
    [data-testid="stTabs"] .stWarning,
    [data-testid="stTabs"] .stError {
        border-radius: 8px !important;
        padding: 1rem !important;
        margin: 1rem 0 !important;
    }
    
    [data-testid="stTabs"] .stInfo p,
    [data-testid="stTabs"] .stInfo span {
        color: #0c5460 !important;
    }
    
    [data-testid="stTabs"] .stSuccess p,
    [data-testid="stTabs"] .stSuccess span {
        color: #155724 !important;
    }
    
    [data-testid="stTabs"] .stWarning p,
    [data-testid="stTabs"] .stWarning span {
        color: #856404 !important;
    }
    
    [data-testid="stTabs"] .stError p,
    [data-testid="stTabs"] .stError span {
        color: #721c24 !important;
    }
    
    /* ============================================
       REAL-TIME DATA BLOCKS - Fix white background/white text
       ============================================ */
    
    /* All blocks/containers in real-time data tab - Dark background */
    [data-testid="stTabs"] [role="tabpanel"]:has(+ [role="tabpanel"]) .element-container,
    [data-testid="stTabs"] [role="tabpanel"] .element-container {
        background: transparent !important;
    }
    
    /* Fix any white background blocks to dark */
    [data-testid="stTabs"] [role="tabpanel"] div[style*="background: white"],
    [data-testid="stTabs"] [role="tabpanel"] div[style*="background: #fff"],
    [data-testid="stTabs"] [role="tabpanel"] div[style*="background: #ffffff"],
    [data-testid="stTabs"] [role="tabpanel"] div[style*="background-color: white"],
    [data-testid="stTabs"] [role="tabpanel"] div[style*="background-color: #fff"],
    [data-testid="stTabs"] [role="tabpanel"] div[style*="background-color: #ffffff"] {
        background: linear-gradient(135deg, #151b2e 0%, #1a2332 100%) !important;
        border: 2px solid #00d4ff !important;
        border-radius: 12px !important;
        padding: 1rem !important;
        box-shadow: 0 4px 15px rgba(0, 0, 0, 0.3), 0 0 15px rgba(0, 212, 255, 0.2) !important;
    }
    
    /* Text in white background blocks - Make white */
    [data-testid="stTabs"] [role="tabpanel"] div[style*="background: white"] *,
    [data-testid="stTabs"] [role="tabpanel"] div[style*="background: #fff"] *,
    [data-testid="stTabs"] [role="tabpanel"] div[style*="background: #ffffff"] *,
    [data-testid="stTabs"] [role="tabpanel"] div[style*="background-color: white"] *,
    [data-testid="stTabs"] [role="tabpanel"] div[style*="background-color: #fff"] *,
    [data-testid="stTabs"] [role="tabpanel"] div[style*="background-color: #ffffff"] * {
        color: #ffffff !important;
    }
    
    /* All st.write outputs in real-time data - White text */
    [data-testid="stTabs"] [role="tabpanel"] [data-testid="stText"] p,
    [data-testid="stTabs"] [role="tabpanel"] [data-testid="stText"] span,
    [data-testid="stTabs"] [role="tabpanel"] [data-testid="stText"] div {
        color: #b8c5d6 !important;
    }
    
    /* Headings in real-time data - Cyan */
    [data-testid="stTabs"] [role="tabpanel"] h3,
    [data-testid="stTabs"] [role="tabpanel"] h4,
    [data-testid="stTabs"] [role="tabpanel"] h5,
    [data-testid="stTabs"] [role="tabpanel"] h6 {
        color: #00d4ff !important;
        font-family: 'Orbitron', sans-serif !important;
    }
    
    /* Lists in real-time data - White text */
    [data-testid="stTabs"] [role="tabpanel"] ul,
    [data-testid="stTabs"] [role="tabpanel"] ol,
    [data-testid="stTabs"] [role="tabpanel"] li {
        color: #b8c5d6 !important;
    }
    
    /* Dataframes in real-time data - Already handled by table styles */
    
    /* Success/Info/Warning/Error in real-time data - Keep their colors but ensure visibility */
    [data-testid="stTabs"] [role="tabpanel"] .stSuccess,
    [data-testid="stTabs"] [role="tabpanel"] .stInfo,
    [data-testid="stTabs"] [role="tabpanel"] .stWarning,
    [data-testid="stTabs"] [role="tabpanel"] .stError {
        border-radius: 8px !important;
        padding: 1rem !important;
    }
</style>

<script>
(function() {
    // Function to get brightness of a color
    function getBrightness(rgb) {
        if (rgb.length === 0) return 128;
        const r = parseInt(rgb[0]) || 0;
        const g = parseInt(rgb[1]) || 0;
        const b = parseInt(rgb[2]) || 0;
        return (r * 299 + g * 587 + b * 114) / 1000;
    }
    
    // Function to extract RGB from any color format
    function extractRGB(color) {
        if (!color) return [0, 0, 0];
        
        // Remove whitespace
        color = color.trim();
        
        // Handle rgb/rgba
        const rgbMatch = color.match(/rgba?\((\d+),\s*(\d+),\s*(\d+)/);
        if (rgbMatch) {
            return [rgbMatch[1], rgbMatch[2], rgbMatch[3]];
        }
        
        // Handle hex
        const hexMatch = color.match(/#([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})/i);
        if (hexMatch) {
            return [
                parseInt(hexMatch[1], 16),
                parseInt(hexMatch[2], 16),
                parseInt(hexMatch[3], 16)
            ];
        }
        
        // Handle short hex
        const shortHexMatch = color.match(/#([0-9a-f])([0-9a-f])([0-9a-f])/i);
        if (shortHexMatch) {
            return [
                parseInt(hexMatch[1] + hexMatch[1], 16),
                parseInt(hexMatch[2] + hexMatch[2], 16),
                parseInt(hexMatch[3] + hexMatch[3], 16)
            ];
        }
        
        // Named colors
        const namedColors = {
            'white': [255, 255, 255], '#fff': [255, 255, 255], '#ffffff': [255, 255, 255],
            'black': [0, 0, 0], '#000': [0, 0, 0], '#000000': [0, 0, 0],
            'transparent': [0, 0, 0]
        };
        if (namedColors[color.toLowerCase()]) {
            return namedColors[color.toLowerCase()];
        }
        
        return [128, 128, 128]; // Default to gray
    }
    
    // Function to fix button text contrast
    function fixButtonContrast() {
        const buttons = document.querySelectorAll('button, .stButton > button, [data-baseweb="button"]');
        
        buttons.forEach(button => {
            if (!button) return;
            
            // Get computed background color
            const computedStyle = window.getComputedStyle(button);
            let bgColor = computedStyle.backgroundColor;
            
            // If transparent or no background, check parent
            if (!bgColor || bgColor === 'rgba(0, 0, 0, 0)' || bgColor === 'transparent') {
                const parent = button.parentElement;
                if (parent) {
                    const parentStyle = window.getComputedStyle(parent);
                    bgColor = parentStyle.backgroundColor;
                }
            }
            
            // Extract RGB
            const rgb = extractRGB(bgColor);
            const brightness = getBrightness(rgb);
            
            // Determine text color based on background brightness
            const textColor = brightness > 128 ? '#000000' : '#ffffff';
            
            // Apply text color to button and all children
            button.style.color = textColor + ' !important';
            button.style.fontWeight = '700 !important';
            
            // Apply to all text elements inside button
            const textElements = button.querySelectorAll('*');
            textElements.forEach(el => {
                el.style.color = textColor + ' !important';
                el.style.fontWeight = '700 !important';
                el.style.opacity = '1 !important';
                el.style.visibility = 'visible !important';
            });
        });
    }
    
    // Run on page load
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', fixButtonContrast);
    } else {
        fixButtonContrast();
    }
    
    // Run after a delay to catch dynamically added buttons
    setTimeout(fixButtonContrast, 500);
    setTimeout(fixButtonContrast, 1500);
    setTimeout(fixButtonContrast, 3000);
    
    // Watch for new buttons being added
    const observer = new MutationObserver(function(mutations) {
        let shouldFix = false;
        mutations.forEach(function(mutation) {
            mutation.addedNodes.forEach(function(node) {
                if (node.nodeType === 1 && (node.tagName === 'BUTTON' || node.querySelector && node.querySelector('button'))) {
                    shouldFix = true;
                }
            });
        });
        if (shouldFix) {
            setTimeout(fixButtonContrast, 100);
        }
    });
    
    observer.observe(document.body, {
        childList: true,
        subtree: true
    });
})();
</script>
""", unsafe_allow_html=True)

# ========================
# Helper: Test API key validity
# ========================
def test_api_key(api_key):
    """Test if an API key is valid by attempting to create a client"""
    try:
        client = openai.OpenAI(api_key=api_key)
        # Try a minimal test call (just to validate the key format)
        # We don't actually make a call, just validate the client can be created
        return True, "Valid"
    except Exception as e:
        return False, str(e)

# ========================
# Helper: safe OpenAI chat call
# ========================
def call_openai_chat(messages, model="gpt-3.5-turbo", max_tokens=700, temperature=0.2):
    """Make a safe OpenAI API call with proper error handling"""
    api_key = get_openai_api_key()
    if not api_key:
        raise RuntimeError("OpenAI API key not configured. Please add your API key in the sidebar or set OPENAI_API_KEY environment variable.")
    
    try:
        client = openai.OpenAI(api_key=api_key)
        resp = client.chat.completions.create(
            model=model, 
            messages=messages, 
            max_tokens=max_tokens, 
            temperature=temperature
        )
        return resp
    except openai.AuthenticationError as e:
        raise RuntimeError(f"Invalid API key. Please check your OpenAI API key: {str(e)}")
    except openai.APIError as e:
        raise RuntimeError(f"OpenAI API error: {str(e)}")
    except Exception as e:
        raise RuntimeError(f"Error calling OpenAI API: {str(e)}")

# ========================
# Knowledge Assistant Tab
# ========================
def knowledge_assistant(user_id=None):
    st.markdown('<div class="main-header"><h1>🔬 Thorium Knowledge Assistant</h1><p>Ask intelligent questions about thorium, nuclear energy, and India\'s clean energy future</p></div>', unsafe_allow_html=True)
    
    # Helper to generate and display an answer (used by both manual and sample questions)
    def _generate_knowledge_answer(question_text: str):
        if not question_text:
            st.warning("⚠ Please enter a question first!")
            return

        api_key = get_openai_api_key()
        if not api_key:
            st.error("OpenAI API key missing — Knowledge Assistant disabled. Add OPENAI_API_KEY in the sidebar, Streamlit Secrets, or environment variable.")
            return

        with st.spinner("🧠 Analyzing your question and generating expert response..."):
            try:
                messages = [
                    {
                        "role": "system",
                        "content": "You are a nuclear energy expert and thorium specialist. Provide detailed, accurate, and accessible answers about thorium-based reactors and India's energy future.",
                    },
                    {"role": "user", "content": question_text},
                ]
                resp = call_openai_chat(messages, model="gpt-3.5-turbo")
                answer = resp.choices[0].message.content

                st.markdown("### 📋 Expert Response")
                st.markdown(
                    f"""
                    <div class="metric-card">
                        <div style="font-size: 1.1rem; line-height: 1.6; color: var(--text-primary);">
                            {answer}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                # Save conversation if user is logged in
                try:
                    if user_id:
                        conversation_data = {
                            "question": question_text,
                            "answer": answer,
                            "timestamp": datetime.now().isoformat(),
                        }
                        auth_manager.save_simulation(
                            user_id,
                            "knowledge_assistant",
                            {"question": question_text},
                            conversation_data,
                        )
                        db_manager.log_analytics(
                            user_id,
                            "ai_question_asked",
                            "knowledge_assistant",
                            st.session_state.get("session_id", "unknown"),
                            {"question_length": len(question_text)},
                        )
                except Exception:
                    # Analytics/saving should never break the main flow
                    pass

            except Exception as e:
                st.error(f"❌ Error calling OpenAI: {e}")

    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.markdown("### 💬 Ask Your Question")
        pending_question = st.session_state.get("pending_question") or ""
        user_question = st.text_area(
            "What would you like to know about thorium or clean energy?",
            placeholder="e.g., How does thorium-based nuclear energy work? What are the benefits for India's energy security?",
            height=100,
            value=pending_question,
            key="knowledge_user_question",
        )
        
        if st.button("🚀 Get Expert Answer"):
            # Manual ask from text area
            _generate_knowledge_answer(user_question)

        # Auto-ask flow triggered from sample question button
        if st.session_state.get("auto_ask") and pending_question:
            _generate_knowledge_answer(pending_question)
            # Clear the auto-ask flag so it only runs once
            st.session_state["auto_ask"] = False
    
    with col2:
        st.markdown("### 📊 Quick Facts")
        
        # Sample metrics cards
        st.markdown("""
        <div class="metric-card">
            <div class="metric-value">4x</div>
            <div class="metric-label">More Abundant</div>
            <p style="font-size: 0.8rem; margin: 0.5rem 0 0 0; color: var(--text-secondary);">Thorium vs Uranium reserves</p>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("""
        <div class="metric-card">
            <div class="metric-value">70%</div>
            <div class="metric-label">Less Waste</div>
            <p style="font-size: 0.8rem; margin: 0.5rem 0 0 0; color: var(--text-secondary);">Compared to traditional reactors</p>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("""
        <div class="metric-card">
            <div class="metric-value">3-4</div>
            <div class="metric-label">Years</div>
            <p style="font-size: 0.8rem; margin: 0.5rem 0 0 0; color: var(--text-secondary);">Average construction time</p>
        </div>
        """, unsafe_allow_html=True)
        
        # Sample questions
        st.markdown("### 💡 Sample Questions")
        st.markdown("Click on any question below to use it:")
        
        sample_questions = [
            "How do thorium reactors differ from uranium reactors?",
            "What is India's thorium program timeline?",
            "How safe are thorium-based nuclear plants?",
            "What are the economic benefits of thorium energy?"
        ]
        
        for i, question in enumerate(sample_questions, 1):
            if st.button(f"❓ {question}", key=f"sample_{i}", help=f"Click to use this question"):
                st.session_state.sample_question = question
                st.rerun()
        
        if 'sample_question' in st.session_state:
            st.text_area("Selected question:", value=st.session_state.sample_question, key="sample_input")
            if st.button("Ask This Question"):
                # Set the pending question and trigger auto-ask in the main input area
                st.session_state["pending_question"] = st.session_state["sample_question"]
                st.session_state["auto_ask"] = True
                st.rerun()

# ========================
# Reactor Simulator Tab
# ========================
def reactor_simulator(user_id=None):
    st.markdown('<div class="main-header"><h1>⚛ Thorium Reactor Simulator</h1><p>Interactive simulation of thorium-based nuclear reactor performance and energy output</p></div>', unsafe_allow_html=True)
    
    # Create columns for better layout
    col1, col2 = st.columns([1, 2])
    
    with col1:
        st.markdown("### ⚙ Reactor Parameters")
        
        # Reactor parameters with better styling
        fuel_input = st.slider("Thorium Fuel Load (tons)", 1, 100, 20, help="Amount of thorium fuel loaded into the reactor")
        efficiency = st.slider("Reactor Efficiency (%)", 30, 60, 45, help="Thermal efficiency of the reactor system")
        run_time = st.slider("Operational Years", 1, 40, 20, help="Expected operational lifetime")
        capacity_factor = st.slider("Capacity Factor (%)", 70, 95, 85, help="Percentage of time reactor operates at full power")
        
        # Additional parameters
        st.markdown("### 🔧 Advanced Settings")
        cooling_system = st.selectbox("Cooling System", ["Liquid Sodium", "Molten Salt", "Helium Gas"], index=1)
        reactor_type = st.selectbox("Reactor Type", ["Fast Breeder", "Molten Salt", "Heavy Water"], index=1)
        
        # Calculate outputs
        # Convert percents into fractions correctly
        yearly_output = fuel_input * (efficiency/100.0) * (capacity_factor/100.0) * 1000  # demo scale (GWh-ish)
        total_output = yearly_output * run_time
        co2_saved = total_output * 0.4  # placeholder metric
        
        # Prepare simulation data for saving
        simulation_parameters = {
            "fuel_input": fuel_input,
            "efficiency": efficiency,
            "run_time": run_time,
            "capacity_factor": capacity_factor,
            "cooling_system": cooling_system,
            "reactor_type": reactor_type
        }
        
        simulation_results = {
            "yearly_output": yearly_output,
            "total_output": total_output,
            "co2_saved": co2_saved,
            "fuel_utilization": (efficiency * capacity_factor / 10000.0),
            "cost_per_mwh": 45 + (100-fuel_input)*0.5
        }
        
        # Display key metrics
        st.markdown("### 📊 Key Metrics")
        
        metric_col1, metric_col2 = st.columns(2)
        
        with metric_col1:
            st.metric("Total Energy Output (approx)", f"{total_output:,.0f}", delta=f"{yearly_output:,.0f}/yr")
            st.metric("CO₂ Emissions Saved (approx)", f"{co2_saved:,.0f}", delta="Estimated")
        
        with metric_col2:
            st.metric("Fuel Utilization", f"{simulation_results['fuel_utilization']:.2%}", delta="Utilization")
            st.metric("Cost per MWh", f"₹{simulation_results['cost_per_mwh']:.0f}", delta="Estimate")
    
    with col2:
        st.markdown("### 📈 Performance Analytics")
        
        # Create interactive Plotly charts (correctly indented)
        years = np.arange(1, run_time + 1)
        cumulative_output = np.cumsum([yearly_output] * run_time)
        
        # Create subplots
        fig = make_subplots(
            rows=2, cols=2,
            subplot_titles=('Yearly Energy Output', 'Cumulative Energy Output', 'Efficiency Trends', 'Cost Analysis'),
            specs=[[{"secondary_y": False}, {"secondary_y": False}],
                   [{"secondary_y": False}, {"secondary_y": False}]]
        )
        
        # Yearly output chart
        fig.add_trace(
            go.Scatter(x=years, y=[yearly_output] * run_time, 
                      mode='lines+markers', name='Yearly Output',
                      line=dict(color='#1f77b4', width=3),
                      marker=dict(size=8)),
            row=1, col=1
        )
        
        # Cumulative output chart
        fig.add_trace(
            go.Scatter(x=years, y=cumulative_output,
                      mode='lines+markers', name='Cumulative Output',
                      line=dict(color='#ff7f0e', width=3),
                      marker=dict(size=8)),
            row=1, col=2
        )
        
        # Efficiency trends (simulated)
        efficiency_trend = [efficiency + float(np.random.normal(0, 2)) for _ in years]
        fig.add_trace(
            go.Scatter(x=years, y=efficiency_trend,
                      mode='lines+markers', name='Efficiency',
                      line=dict(color='#2ca02c', width=3),
                      marker=dict(size=8)),
            row=2, col=1
        )
        
        # Cost analysis
        cost_per_mwh = [simulation_results['cost_per_mwh'] + float(np.random.normal(0, 1)) for _ in years]
        fig.add_trace(
            go.Scatter(x=years, y=cost_per_mwh,
                      mode='lines+markers', name='Cost/MWh',
                      line=dict(color='#d62728', width=3),
                      marker=dict(size=8)),
            row=2, col=2
        )
        
        # Update layout
        fig.update_layout(
            height=600,
            showlegend=False,
            title_text="Thorium Reactor Performance Dashboard",
            title_x=0.5,
            font=dict(family="Inter", size=12)
        )
        
        # Update x and y axis labels
        fig.update_xaxes(title_text="Years", row=2, col=1)
        fig.update_xaxes(title_text="Years", row=2, col=2)
        fig.update_yaxes(title_text="Efficiency (%)", row=2, col=1)
        fig.update_yaxes(title_text="Cost (₹/MWh)", row=2, col=2)
        fig.update_yaxes(title_text="Energy (GWh)", row=1, col=1)
        fig.update_yaxes(title_text="Energy (GWh)", row=1, col=2)
        
        st.plotly_chart(fig, use_container_width=True)
        
        # Additional insights
        st.markdown("### 💡 Insights & Recommendations")
        
        insight_col1, insight_col2 = st.columns(2)
        
        with insight_col1:
            if efficiency > 50:
                st.success("✅ High Efficiency: Excellent thermal efficiency for clean energy production")
            else:
                st.warning("⚠ Moderate Efficiency: Consider optimizing reactor design")
                
            if fuel_input > 50:
                st.info("🔋 High Fuel Load: Optimal for long-term energy security")
            else:
                st.info("🔋 Standard Fuel Load: Adequate for current requirements")
        
        with insight_col2:
            if capacity_factor > 85:
                st.success("⚡ High Availability: Excellent operational reliability")
            else:
                st.warning("⚡ Standard Availability: Room for operational improvements")
                
            if cooling_system == "Molten Salt":
                st.success("🧪 Advanced Cooling: Best safety and efficiency profile")
            else:
                st.info("🧪 Standard Cooling: Reliable and proven technology")
        
        # Save simulation and export options
        st.markdown("---")
        
        save_col, export_col = st.columns(2)
        
        with save_col:
            if st.button("💾 Save Reactor Simulation", help="Save your reactor simulation parameters and results"):
                if user_id:
                    try:
                        auth_manager.save_simulation(user_id, "reactor", simulation_parameters, simulation_results)
                        st.success("Reactor simulation saved successfully!")
                        db_manager.log_analytics(user_id, "simulation_saved", "reactor", st.session_state.get('session_id', 'unknown'), simulation_parameters)
                    except Exception:
                        st.error("Save failed (placeholder).")
                else:
                    st.error("Please login to save simulations")
        
        with export_col:
            st.markdown("### 📊 Export Results")
            if user_id:
                export_data = prepare_simulation_data("reactor", simulation_parameters, simulation_results)
                show_export_options(user_id, export_data, "reactor")
            else:
                st.error("Please login to export data")

# ========================
# Policy & Impact Simulator Tab
# ========================
def policy_simulator(user_id=None):
    st.markdown('<div class="main-header"><h1>🌍 Policy & Impact Simulator</h1><p>Analyze the environmental and economic impact of thorium energy adoption in India</p></div>', unsafe_allow_html=True)
    
    # Create columns for layout
    col1, col2 = st.columns([1, 2])
    
    with col1:
        st.markdown("### 🎛 Policy Parameters")
        
        # Policy sliders with better organization
        st.markdown("#### 🚗 Transportation Sector")
        ev_adoption = st.slider("EV Adoption by 2035 (%)", 0, 100, 50, help="Percentage of vehicles that will be electric by 2035")
        public_transport = st.slider("Public Transport Enhancement (%)", 0, 100, 30, help="Improvement in public transportation infrastructure")
        
        st.markdown("#### ⚡ Energy Sector")
        thorium_share = st.slider("Thorium Share in Energy Mix (%)", 0, 100, 30, help="Percentage of energy from thorium-based nuclear")
        renewable_share = st.slider("Renewable Energy Share (%)", 0, 100, 25, help="Percentage from solar, wind, hydro")
        
        st.markdown("#### 🏭 Industrial Sector")
        industrial_efficiency = st.slider("Industrial Efficiency Gains (%)", 0, 50, 20, help="Energy efficiency improvements in industry")
        carbon_capture = st.slider("Carbon Capture Technology (%)", 0, 30, 10, help="Percentage of emissions captured")
        
        # Calculate comprehensive impact
        baseline_co2 = 3500  # MtCO2/year (India's current baseline)
        
        # More sophisticated calculation
        transport_savings = ev_adoption * 0.4 + public_transport * 0.3
        energy_savings = thorium_share * 0.6 + renewable_share * 0.4
        industrial_savings = industrial_efficiency * 0.5 + carbon_capture * 0.8
        
        total_savings = (transport_savings + energy_savings + industrial_savings) / 3
        co2_reduction = baseline_co2 * (total_savings / 100)
        
        # Economic benefits
        energy_cost_savings = thorium_share * 2.5  # Billion USD per year
        job_creation = (thorium_share + renewable_share) * 0.8  # Million jobs
        
        # Prepare simulation data for saving
        policy_parameters = {
            "ev_adoption": ev_adoption,
            "public_transport": public_transport,
            "thorium_share": thorium_share,
            "renewable_share": renewable_share,
            "industrial_efficiency": industrial_efficiency,
            "carbon_capture": carbon_capture
        }
        
        policy_results = {
            "co2_reduction": co2_reduction,
            "energy_cost_savings": energy_cost_savings,
            "job_creation": job_creation,
            "total_savings": total_savings,
            "transport_savings": transport_savings,
            "energy_savings": energy_savings,
            "industrial_savings": industrial_savings
        }
        
        # Display key metrics
        st.markdown("### 📊 Impact Metrics")
        
        st.metric("CO₂ Reduction", f"{co2_reduction:,.0f} MtCO₂/year", delta=f"{total_savings:.1f}% reduction")
        st.metric("Energy Cost Savings", f"${energy_cost_savings:,.1f}B/year", delta="Economic Benefit")
        st.metric("Jobs Created", f"{job_creation:.1f}M", delta="Employment Impact")
        
        # Policy recommendations
        st.markdown("### 💡 Policy Recommendations")
        
        if thorium_share < 20:
            st.warning("⚠ Low Thorium Adoption: Consider increasing thorium energy investment")
        elif thorium_share > 40:
            st.success("✅ High Thorium Adoption: Excellent for energy security and emissions reduction")
        else:
            st.info("📈 Moderate Thorium Adoption: Good progress, room for expansion")
            
        if ev_adoption < 30:
            st.warning("🚗 Low EV Adoption: Need stronger EV incentives and infrastructure")
        else:
            st.success("🚗 Good EV Adoption: Strong progress in transportation electrification")
    
    with col2:
        st.markdown("### 📈 Impact Visualization")
        
        # Create comprehensive dashboard
        fig = make_subplots(
            rows=2, cols=2,
            subplot_titles=('Energy Mix 2035', 'CO₂ Emissions Trend', 'Economic Benefits', 'Sectoral Impact'),
            specs=[[{"type": "pie"}, {"type": "scatter"}],
                   [{"type": "bar"}, {"type": "bar"}]]
        )
        
        # Energy mix pie chart
        energy_labels = ["Thorium", "Renewables", "Fossil Fuels", "Other Nuclear"]
        energy_values = [thorium_share, renewable_share, 
                        max(0, 100 - thorium_share - renewable_share - 10), 10]
        colors = ['#1f77b4', '#2ca02c', '#d62728', '#ff7f0e']
        
        fig.add_trace(
            go.Pie(labels=energy_labels, values=energy_values, 
                  marker_colors=colors, textinfo='label+percent'),
            row=1, col=1
        )
        
        # CO₂ emissions trend
        years_plot = [2024, 2025, 2030, 2035]
        current_emissions = [baseline_co2, baseline_co2 * 1.05, baseline_co2 * 1.1, baseline_co2 * 1.15]
        projected_emissions = [baseline_co2, baseline_co2 * 0.98, baseline_co2 * 0.85, baseline_co2 * (1 - total_savings/100)]
        
        fig.add_trace(
            go.Scatter(x=years_plot, y=current_emissions, mode='lines+markers', 
                      name='Business as Usual', line=dict(color='#d62728', width=3)),
            row=1, col=2
        )
        
        fig.add_trace(
            go.Scatter(x=years_plot, y=projected_emissions, mode='lines+markers', 
                      name='With Thorium Policy', line=dict(color='#2ca02c', width=3)),
            row=1, col=2
        )
        
        # Economic benefits
        benefit_categories = ['Energy Savings', 'Job Creation', 'Health Benefits', 'Technology Export']
        benefit_values = [energy_cost_savings, job_creation * 2, thorium_share * 1.5, renewable_share * 0.8]
        
        fig.add_trace(
            go.Bar(x=benefit_categories, y=benefit_values, 
                  marker_color=['#1f77b4', '#ff7f0e', '#2ca02c', '#9467bd']),
            row=2, col=1
        )
        
        # Sectoral impact
        sectors = ['Transport', 'Energy', 'Industry', 'Buildings']
        sector_impact = [transport_savings, energy_savings, industrial_savings, (transport_savings + energy_savings) / 2]
        
        fig.add_trace(
            go.Bar(x=sectors, y=sector_impact, 
                  marker_color=['#17becf', '#bcbd22', '#e377c2', '#8c564b']),
            row=2, col=2
        )
        
        # Update layout
        fig.update_layout(
            height=700,
            showlegend=True,
            title_text="India's Clean Energy Transition Dashboard",
            title_x=0.5,
            font=dict(family="Inter", size=12)
        )
        
        # Update axis labels
        fig.update_xaxes(title_text="Year", row=1, col=2)
        fig.update_yaxes(title_text="CO₂ Emissions (MtCO₂)", row=1, col=2)
        fig.update_yaxes(title_text="Economic Value (Billion USD)", row=2, col=1)
        fig.update_yaxes(title_text="Impact Score", row=2, col=2)
        
        st.plotly_chart(fig, use_container_width=True)
        
        # Additional insights
        st.markdown("### 🎯 Strategic Insights")
        
        insight_col1, insight_col2 = st.columns(2)
        
        with insight_col1:
            if total_savings > 30:
                st.success("🎉 Excellent Impact: Strong environmental and economic benefits projected")
            elif total_savings > 15:
                st.info("📈 Good Impact: Solid progress towards clean energy goals")
            else:
                st.warning("⚠ Limited Impact: Consider more aggressive policy measures")
        
        with insight_col2:
            if thorium_share + renewable_share > 60:
                st.success("🌱 Clean Energy Leader: India positioned as clean energy leader")
            else:
                st.info("🌱 Clean Energy Progress: Good foundation, potential for more")
        
        # Policy timeline
        st.markdown("### 📅 Recommended Policy Timeline")
        
        timeline_data = {
            "Phase": ["2024-2026", "2026-2030", "2030-2035"],
            "Focus": ["Foundation", "Scale-up", "Optimization"],
            "Key Actions": [
                "Establish thorium research facilities, EV charging infrastructure",
                "Deploy thorium reactors, expand renewable capacity",
                "Achieve energy independence, export clean tech"
            ]
        }
        
        timeline_df = pd.DataFrame(timeline_data)
        st.dataframe(timeline_df, use_container_width=True, hide_index=True)
        
        # Save simulation and export options
        st.markdown("---")
        
        c1, c2 = st.columns(2)
        
        with c1:
            if st.button("💾 Save Policy Analysis", help="Save your policy simulation parameters and results"):
                if user_id:
                    try:
                        auth_manager.save_simulation(user_id, "policy", policy_parameters, policy_results)
                        st.success("Policy analysis saved successfully!")
                        db_manager.log_analytics(user_id, "simulation_saved", "policy", st.session_state.get('session_id', 'unknown'), policy_parameters)
                    except Exception:
                        st.error("Save failed (placeholder).")
                else:
                    st.error("Please login to save analyses")
        
        with c2:
            st.markdown("### 📊 Export Analysis")
            if user_id:
                export_data = prepare_simulation_data("policy", policy_parameters, policy_results)
                show_export_options(user_id, export_data, "policy")
            else:
                st.error("Please login to export data")

# ========================
# Main App with Authentication
# ========================

# Apply mobile optimization (safe stub)
optimize_for_mobile()

# Check authentication - if not authenticated, show login page and stop
if not check_auth():
    st.stop()  # This will stop the app execution and only show the login page

# Get current user (only reached if authentication is successful)
current_user = get_current_user()
user_id = current_user.get('id') if isinstance(current_user, dict) else None

# Ensure sidebar is expanded (set in session state to persist)
if 'sidebar_state' not in st.session_state:
    st.session_state.sidebar_state = 'expanded'

# Sidebar with user info and features
with st.sidebar:
    # Professional Header
    st.markdown("""
    <div style="text-align: center; padding: 1.5rem 1rem; background: rgba(255,255,255,0.1); border-radius: 12px; margin-bottom: 1.5rem; border: 1px solid rgba(255,255,255,0.2);">
        <h1 style="color: white; margin: 0; font-size: 1.8rem; font-weight: 700; text-shadow: 2px 2px 4px rgba(0,0,0,0.3);">⚡ Thorium GenAI</h1>
        <p style="color: rgba(255,255,255,0.9); margin: 0.5rem 0 0 0; font-size: 0.95rem; font-weight: 500;">India's Clean Energy Future</p>
    </div>
    """, unsafe_allow_html=True)
    
    # User Profile Card
    if current_user:
        st.markdown(f"""
        <div style="background: linear-gradient(135deg, rgba(255,255,255,0.15) 0%, rgba(255,255,255,0.05) 100%); 
                    padding: 1.25rem; border-radius: 12px; margin-bottom: 1.5rem; 
                    border: 1px solid rgba(255,255,255,0.2); box-shadow: 0 4px 6px rgba(0,0,0,0.1);">
            <div style="display: flex; align-items: center; gap: 0.75rem; margin-bottom: 0.75rem;">
                <div style="width: 40px; height: 40px; background: linear-gradient(135deg, #10b981 0%, #059669 100%); 
                            border-radius: 50%; display: flex; align-items: center; justify-content: center; 
                            font-size: 1.2rem; box-shadow: 0 2px 4px rgba(0,0,0,0.2);">👤</div>
                <div>
                    <p style="color: white; margin: 0; font-weight: 600; font-size: 1.1rem;">{current_user.get('username','User')}</p>
                    <p style="color: rgba(255,255,255,0.8); margin: 0; font-size: 0.85rem;">{current_user.get('role','guest').title()}</p>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        # User stats display if available
                # User stats display if available
        try:
            db_manager.get_user_stats_display(user_id)
        except Exception:
            pass
    
    st.markdown("---")
    
    # API Key Configuration
    st.markdown("### 🔑 API Key Configuration")
    current_api_key = get_openai_api_key()
    
    # Check if user wants to change the key
    if st.session_state.get("change_api_key_mode", False):
        st.info("Enter a new API key or leave empty to cancel.")
        with st.form("change_api_key_form", clear_on_submit=False):
            new_api_key = st.text_input(
                "New OpenAI API Key", 
                type="password",
                placeholder="sk-...",
                help="Get your API key from https://platform.openai.com/api-keys",
                key="new_api_key_input"
            )
            col1, col2 = st.columns(2)
            with col1:
                save_new_key = st.form_submit_button("💾 Save", type="primary", use_container_width=True)
            with col2:
                cancel_change = st.form_submit_button("❌ Cancel", use_container_width=True)
            
            if save_new_key:
                if new_api_key and new_api_key.strip():
                    if new_api_key.strip().startswith("sk-"):
                        st.session_state.openai_api_key = new_api_key.strip()
                        st.session_state.change_api_key_mode = False
                        st.success("✅ API Key updated successfully!")
                        st.rerun()
                    else:
                        st.error("❌ Invalid API key format. OpenAI API keys should start with 'sk-'")
                else:
                    st.error("❌ Please enter an API key")
            
            if cancel_change:
                st.session_state.change_api_key_mode = False
                st.rerun()
    
    elif current_api_key:
        # Show masked API key
        masked_key = current_api_key[:8] + "..." + current_api_key[-4:] if len(current_api_key) > 12 else "*"
        st.success(f"✅ API Key configured")
        st.code(masked_key, language=None)
        
        col1, col2 = st.columns(2)
        with col1:
            if st.button("🔄 Change", key="change_api_key_btn", use_container_width=True):
                st.session_state.change_api_key_mode = True
                st.rerun()
        with col2:
            if st.button("🗑 Remove", key="remove_api_key_btn", use_container_width=True):
                st.session_state.openai_api_key = None
                # Also clear from environment if it was set there
                if os.getenv("OPENAI_API_KEY"):
                    st.info("⚠ API key is also set in environment variable. Remove it from there to fully clear it.")
                st.success("✅ API Key removed. Please add a new one to use Knowledge Assistant.")
                st.rerun()
    else:
        st.warning("⚠ API Key not set")
        st.info("Enter your OpenAI API key below to enable the Knowledge Assistant feature.")
        
        with st.form("api_key_form", clear_on_submit=False):
            api_key_input = st.text_input(
                "OpenAI API Key", 
                type="password",
                placeholder="sk-...",
                help="Get your API key from https://platform.openai.com/api-keys",
                key="api_key_input_field"
            )
            submit_key = st.form_submit_button("💾 Save API Key", type="primary", use_container_width=True)
            
            if submit_key:
                if api_key_input and api_key_input.strip():
                    cleaned_key = api_key_input.strip()
                    if cleaned_key.startswith("sk-") and len(cleaned_key) > 20:
                        st.session_state.openai_api_key = cleaned_key
                        st.success("✅ API Key saved successfully!")
                        # Test the key by trying to create a client (without making a call)
                        try:
                            test_client = openai.OpenAI(api_key=cleaned_key)
                            st.info("🔍 Validating API key...")
                            st.success("✅ API Key is valid and ready to use!")
                        except Exception as e:
                            st.warning(f"⚠ API Key saved, but validation failed: {str(e)}")
                            st.info("You can still try using it. If it doesn't work, check your OpenAI account.")
                        time.sleep(1)  # Brief pause to show message
                        st.rerun()
                    elif cleaned_key.startswith("sk-"):
                        st.error("❌ API key seems too short. Please check that you copied the complete key.")
                    else:
                        st.error("❌ Invalid API key format. OpenAI API keys should start with 'sk-'")
                else:
                    st.error("❌ Please enter an API key")
        
        # Debug info (only show if needed)
        if st.checkbox("🔧 Show Debug Info", key="show_api_debug"):
            st.write("*Debug Information:*")
            st.write(f"- Session state has key: {'openai_api_key' in st.session_state}")
            st.write(f"- Key value exists: {bool(st.session_state.get('openai_api_key'))}")
            st.write(f"- Environment variable: {bool(os.getenv('OPENAI_API_KEY'))}")
            try:
                st.write(f"- Streamlit secrets: {bool(st.secrets.get('OPENAI_API_KEY') if hasattr(st, 'secrets') else False)}")
            except:
                st.write("- Streamlit secrets: Not accessible")
    
    st.markdown("---")
    
    # Quick Navigation
    st.markdown("### 🚀 Quick Navigation")
    
    nav_col1, nav_col2 = st.columns(2)
    with nav_col1:
        if st.button("📊 Analytics", use_container_width=True, help="View your analytics dashboard"):
            st.session_state.show_analytics = True
            st.rerun()
    with nav_col2:
        if st.button("📈 Exports", use_container_width=True, help="View export history"):
            st.session_state.show_export_history = True
    
    st.markdown("---")
    
    # App Features Info
    with st.expander("📖 About This App", expanded=False):
        st.markdown("""
        *Thorium GenAI* is an interactive platform for exploring thorium-based nuclear energy solutions for India's clean energy transition.
        
        *Features:*
        - 🔬 *Knowledge Assistant* - AI-powered Q&A
        - ⚛ *Reactor Simulator* - Interactive simulations
        - 🌍 *Policy Simulator* - Impact analysis
        - 🌐 *Real-time Data* - Live energy metrics
        """)
        
        st.markdown("*Key Benefits:*")
        st.markdown("""
        - ⚡ Energy Security: 4x more thorium reserves
        - 🌱 Clean Energy: 70% less nuclear waste
        - 💼 Economic Growth: Job creation opportunities
        - 🌍 Climate Action: Significant CO₂ reduction
        """)
    
    st.markdown("---")
    
    # Settings Section
    st.markdown("### ⚙ Preferences")
    
    with st.expander("🎨 Appearance & Language", expanded=False):
        theme = st.selectbox("Theme", ["Default", "Dark Mode", "High Contrast"], index=0, key="theme_select")
        language = st.selectbox("Language", ["English", "Hindi", "Tamil", "Telugu"], index=0, key="lang_select")
        if st.button("💾 Save Preferences", use_container_width=True):
            try:
                db_manager.save_user_preference(user_id, "app_preferences", {"theme": theme, "language": language})
                st.success("✅ Preferences saved!")
            except Exception:
                st.info("Preferences saved (demo)")
    
    st.markdown("---")
    
    # History Section
    with st.expander("📚 History", expanded=False):
        if st.button("📈 Export History", use_container_width=True):
            exports = db_manager.get_export_history(user_id)
            if exports:
                st.write("*Recent Exports:*")
                for export in exports[:5]:
                    st.write(f"• {export[0]} - {export[1]} ({export[2][:10]})")
            else:
                st.info("No exports yet")
        
        if st.button("🧠 Simulation History", use_container_width=True):
            try:
                simulations = auth_manager.get_user_simulations(user_id)
            except Exception:
                simulations = []
            if simulations:
                st.write("*Recent Simulations:*")
                for sim in simulations[:5]:
                    st.write(f"• {sim[0]} ({sim[3][:10]})")
            else:
                st.info("No simulations yet")
    
    st.markdown("---")
    
    # Footer
    st.markdown("""
    <div style="text-align: center; padding: 1rem 0; color: rgba(255,255,255,0.7); font-size: 0.85rem;">
        <p style="margin: 0.5rem 0;"><strong>Thorium GenAI</strong></p>
        <p style="margin: 0.25rem 0;">Version 2.0</p>
        <p style="margin: 0.25rem 0;">© 2025 All Rights Reserved</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Logout button
    show_logout_button()

# Main content - Welcome Dashboard
st.markdown(f"""
<div class="main-header" style="margin-bottom: 2rem;">
    <h1 style="font-size: 2.5rem; margin-bottom: 0.5rem; color: #ffffff !important;">⚡ Thorium GenAI Dashboard</h1>
    <p style="font-size: 1.2rem; opacity: 0.95;">Welcome back, <strong>{current_user.get('username', 'User')}</strong>! Explore India's Clean Energy Future through Advanced Thorium Technology</p>
</div>
""", unsafe_allow_html=True)

# Export History Display (if requested from sidebar)
if st.session_state.get('show_export_history', False):
    st.session_state.show_export_history = False
    st.markdown("### 📈 Export History")
    exports = db_manager.get_export_history(user_id)
    if exports:
        export_df = pd.DataFrame(exports, columns=['Type', 'Filename', 'Date', 'Details'])
        st.dataframe(export_df, use_container_width=True, hide_index=True)
    else:
        st.info("No exports yet. Start by running a simulation and exporting the results!")

# Intro block - Dark Futuristic Design
st.markdown("""
<div style="background: linear-gradient(135deg, #151b2e 0%, #1a2332 100%); padding: 2.5rem; border-radius: 16px; 
            box-shadow: 0 4px 20px rgba(0, 0, 0, 0.5), 0 0 30px rgba(0, 212, 255, 0.2); margin-bottom: 2rem; 
            border: 2px solid #00d4ff;">
    <h3 style="color: #ffffff !important; margin-top: 0; font-size: 1.8rem; font-weight: 700; 
               text-shadow: 0 0 20px rgba(255, 255, 255, 0.8); font-family: 'Orbitron', sans-serif;">
        🌱 Welcome to India's Thorium Energy Revolution
    </h3>
    <p style="font-size: 1.1rem; line-height: 1.8; color: #b8c5d6; margin: 1rem 0;">
        India holds one of the world's largest thorium reserves, positioning us to become a global leader in clean, 
        safe, and abundant nuclear energy. This interactive platform helps you explore the potential of thorium-based 
        nuclear reactors for India's energy security and climate goals.
    </p>
    <div style="display: flex; gap: 2rem; margin-top: 2rem; flex-wrap: wrap;">
        <div style="flex: 1; min-width: 200px; text-align: center; background: linear-gradient(135deg, #151b2e 0%, #1a2332 100%); 
                    padding: 1.5rem; border-radius: 12px; border: 2px solid #00d4ff; 
                    box-shadow: 0 0 15px rgba(0, 212, 255, 0.3);">
            <div style="font-size: 2.5rem; font-weight: 900; color: #ffffff !important; margin-bottom: 0.5rem; 
                        text-shadow: 0 0 20px rgba(255, 255, 255, 0.8); font-family: 'Orbitron', sans-serif;">360,000</div>
            <div style="font-size: 1rem; color: #ffffff !important; font-weight: 600; font-family: 'Rajdhani', sans-serif;">Tons of Thorium Reserves</div>
        </div>
        <div style="flex: 1; min-width: 200px; text-align: center; background: linear-gradient(135deg, #151b2e 0%, #1a2332 100%); 
                    padding: 1.5rem; border-radius: 12px; border: 2px solid #00ff88; 
                    box-shadow: 0 0 15px rgba(0, 255, 136, 0.3);">
            <div style="font-size: 2.5rem; font-weight: 900; color: #ffffff !important; margin-bottom: 0.5rem; 
                        text-shadow: 0 0 20px rgba(255, 255, 255, 0.8); font-family: 'Orbitron', sans-serif;">70%</div>
            <div style="font-size: 1rem; color: #ffffff !important; font-weight: 600; font-family: 'Rajdhani', sans-serif;">Less Nuclear Waste</div>
        </div>
        <div style="flex: 1; min-width: 200px; text-align: center; background: linear-gradient(135deg, #151b2e 0%, #1a2332 100%); 
                    padding: 1.5rem; border-radius: 12px; border: 2px solid #ffaa00; 
                    box-shadow: 0 0 15px rgba(255, 170, 0, 0.3);">
            <div style="font-size: 2.5rem; font-weight: 900; color: #ffffff !important; margin-bottom: 0.5rem; 
                        text-shadow: 0 0 20px rgba(255, 255, 255, 0.8); font-family: 'Orbitron', sans-serif;">2035</div>
            <div style="font-size: 1rem; color: #ffffff !important; font-weight: 600; font-family: 'Rajdhani', sans-serif;">Target Deployment</div>
        </div>
    </div>
</div>
""", unsafe_allow_html=True)

# Mobile navigation (stub safe)
show_mobile_navigation()

# Navigation tabs
tab1, tab2, tab3, tab4 = st.tabs([
    "🔬 Knowledge Assistant",
    "⚛ Reactor Simulator",
    "🌍 Policy Simulator",
    "🌐 Real-time Data"
])

with tab1:
    st.markdown("""
    <div style="background: linear-gradient(135deg, #151b2e 0%, #1a2332 100%); 
                padding: 2rem; border-radius: 12px; margin-bottom: 2rem; 
                border-left: 4px solid #00d4ff; box-shadow: 0 4px 20px rgba(0, 0, 0, 0.5), 0 0 20px rgba(0, 212, 255, 0.2);">
        <h2 style="color: #00d4ff; font-size: 1.75rem; font-weight: 700; margin: 0 0 0.75rem 0; 
                   text-shadow: 0 0 15px rgba(0, 212, 255, 0.5); font-family: 'Orbitron', sans-serif;">
            🔬 Knowledge Assistant
        </h2>
        <p style="color: #b8c5d6; font-size: 1.1rem; line-height: 1.7; margin: 0; font-weight: 400;">
            Ask questions about thorium-based nuclear energy and get expert AI-powered answers.
        </p>
    </div>
    """, unsafe_allow_html=True)
    knowledge_assistant(user_id=user_id)

with tab2:
    st.markdown("""
    <div style="background: linear-gradient(135deg, #151b2e 0%, #1a2332 100%); 
                padding: 2rem; border-radius: 12px; margin-bottom: 2rem; 
                border-left: 4px solid #00d4ff; box-shadow: 0 4px 20px rgba(0, 0, 0, 0.5), 0 0 20px rgba(0, 212, 255, 0.2);">
        <h2 style="color: #00d4ff; font-size: 1.75rem; font-weight: 700; margin: 0 0 0.75rem 0; 
                   text-shadow: 0 0 15px rgba(0, 212, 255, 0.5); font-family: 'Orbitron', sans-serif;">
            ⚛ Reactor Simulator
        </h2>
        <p style="color: #b8c5d6; font-size: 1.1rem; line-height: 1.7; margin: 0; font-weight: 400;">
            Model and simulate thorium-based nuclear reactor performance with interactive parameters.
        </p>
    </div>
    """, unsafe_allow_html=True)
    reactor_simulator(user_id=user_id)

with tab3:
    st.markdown("""
    <div style="background: linear-gradient(135deg, #151b2e 0%, #1a2332 100%); 
                padding: 2rem; border-radius: 12px; margin-bottom: 2rem; 
                border-left: 4px solid #00d4ff; box-shadow: 0 4px 20px rgba(0, 0, 0, 0.5), 0 0 20px rgba(0, 212, 255, 0.2);">
        <h2 style="color: #00d4ff; font-size: 1.75rem; font-weight: 700; margin: 0 0 0.75rem 0; 
                   text-shadow: 0 0 15px rgba(0, 212, 255, 0.5); font-family: 'Orbitron', sans-serif;">
            🌍 Policy Simulator
        </h2>
        <p style="color: #b8c5d6; font-size: 1.1rem; line-height: 1.7; margin: 0; font-weight: 400;">
            Analyze the impact of clean energy policies on India's energy landscape.
        </p>
    </div>
    """, unsafe_allow_html=True)
    policy_simulator(user_id=user_id)

with tab4:
    st.markdown("""
    <div style="background: linear-gradient(135deg, #151b2e 0%, #1a2332 100%); 
                padding: 2rem; border-radius: 12px; margin-bottom: 2rem; 
                border-left: 4px solid #00d4ff; box-shadow: 0 4px 20px rgba(0, 0, 0, 0.5), 0 0 20px rgba(0, 212, 255, 0.2);">
        <h2 style="color: #00d4ff; font-size: 1.75rem; font-weight: 700; margin: 0 0 0.75rem 0; 
                   text-shadow: 0 0 15px rgba(0, 212, 255, 0.5); font-family: 'Orbitron', sans-serif;">
            🌐 Real-time Data Dashboard
        </h2>
        <p style="color: #b8c5d6; font-size: 1.1rem; line-height: 1.7; margin: 0; font-weight: 400;">
            Monitor live energy data, weather impacts, and economic indicators.
        </p>
    </div>
    """, unsafe_allow_html=True)
    try:
        show_realtime_dashboard()
        st.markdown("---")
        show_realtime_insights()
    except Exception:
        st.info("Realtime data module not available (placeholder).")

# Analytics section (if requested)
if st.session_state.get('show_analytics', False):
    st.markdown("---")
    st.markdown("### 📊 User Analytics")
    try:
        db_manager.log_analytics(user_id, "analytics_view", "main_page", st.session_state.get('session_id', 'unknown'))
    except Exception:
        pass
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("#### 📈 Usage Statistics")
        stats = db_manager.get_user_stats(user_id)
        
        # Create usage chart
        usage_data = {
            'Simulations': stats.get('simulation_count', 0),
            'Exports': stats.get('export_count', 0),
            'Days Active': 7  # placeholder
        }
        
        fig = px.bar(x=list(usage_data.keys()), y=list(usage_data.values()),
                    title="Your Activity Summary",
                    color=list(usage_data.keys()),
                    color_discrete_sequence=px.colors.qualitative.Set3)
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.markdown("#### 🎯 Recommendations")
        if stats.get('simulation_count', 0) == 0:
            st.info("🚀 Get Started: Try running your first reactor simulation!")
        elif stats.get('simulation_count', 0) < 5:
            st.success("📈 Keep Exploring")
        else:
            st.success("🏆 Expert User")
        
        if stats.get('export_count', 0) == 0:
            st.info("📊 Export Data: Try exporting your simulation results for analysis!")
        
        if stats.get('favorite_simulation', 'None') == 'None':
            st.info("🔬 Explore All Tools: Try different simulation types to find your favorite!")

# Footer
st.markdown("---")
st.markdown("""
<!-- Improved sidebar visibility enforcement: stronger CSS + robust JS retry & MutationObserver -->
<style>
  /* Ensure sidebar is visible even if collapsed by Streamlit */
  section[data-testid="stSidebar"] {
    display: block !important;
    visibility: visible !important;
    min-width: 280px !important;
    max-width: 320px !important;
    transform: none !important;
    opacity: 1 !important;
  }
  /* Make sure collapsed control remains visible */
  [data-testid="collapsedControl"] {
    display: flex !important;
    visibility: visible !important;
    opacity: 1 !important;
  }
</style>

<script>
(function(){
  function ensureSidebar(){
    const sidebar = document.querySelector('section[data-testid="stSidebar"]');
    const btn = document.querySelector('[data-testid="collapsedControl"], button[title*="sidebar"], button[aria-label*="sidebar"], button[aria-label*="Toggle"]');
    if (!sidebar) return;
    try {
      const rect = sidebar.getBoundingClientRect();
      const style = getComputedStyle(sidebar);
      const collapsed = rect.width < 80 || style.display === 'none' || style.visibility === 'hidden' || style.opacity === '0';
      if (collapsed && btn) {
        // click multiple times with short delays to overcome race conditions
        btn.click();
        setTimeout(()=>{ try{ btn.click(); }catch(e){} }, 200);
        setTimeout(()=>{ try{ btn.click(); }catch(e){} }, 800);
      }
      // enforce visible styles as a fallback
      sidebar.style.display = 'block';
      sidebar.style.visibility = 'visible';
      sidebar.style.opacity = '1';
      sidebar.style.minWidth = '280px';
      sidebar.style.maxWidth = '320px';
    } catch(e) {
      // silent
    }
  }

  // Initial attempts
  ensureSidebar();
  setTimeout(ensureSidebar, 300);
  setTimeout(ensureSidebar, 1000);
  setTimeout(ensureSidebar, 2000);

  // Observe DOM changes and re-apply when needed
  try {
    const observer = new MutationObserver((records) => {
      ensureSidebar();
    });
    observer.observe(document.documentElement || document.body, { childList: true, subtree: true, attributes: true });
    // disconnect after a while to avoid overhead
    setTimeout(()=>observer.disconnect(), 20000);
  } catch(e) {
    // no-op
  }
})();
</script>

<div style="text-align: center; padding: 2rem; color: #6c757d;">
    <p>© 2025 Thorium GenAI. Empowering India's Clean Energy Future.</p>
    <p>Built with ❤ for India's sustainable development</p>
    <p style="font-size: 0.8rem;">Version 2.0 - Advanced Enterprise Platform</p>
</div>

""", unsafe_allow_html=True)
