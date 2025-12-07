# auth.py - Authentication and User Management System
import streamlit as st
import sqlite3
import hashlib
import secrets
from datetime import datetime, timedelta
import os
import time
import re

# Try to import JWT, fallback to simple token if not available
try:
    import jwt
    JWT_AVAILABLE = True
except ImportError:
    JWT_AVAILABLE = False
    print("JWT not available, using simple token authentication")

class AuthManager:
    def __init__(self, db_path="thorium_app.db"):
        self.db_path = db_path
        self.secret_key = os.getenv("SECRET_KEY", "thorium-secret-key-2024")
        self.init_database()
    
    def init_database(self):
        """Initialize the database with users table"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT DEFAULT 'user',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_login TIMESTAMP,
                preferences TEXT DEFAULT '{}'
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS user_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                session_token TEXT UNIQUE,
                expires_at TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS simulation_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                simulation_type TEXT,
                parameters TEXT,
                results TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def hash_password(self, password):
        """Hash password using SHA-256 with salt"""
        salt = secrets.token_hex(16)
        password_hash = hashlib.sha256((password + salt).encode()).hexdigest()
        return f"{salt}:{password_hash}"
    
    def verify_password(self, password, stored_hash):
        """Verify password against stored hash"""
        try:
            salt, hash_value = stored_hash.split(':')
            password_hash = hashlib.sha256((password + salt).encode()).hexdigest()
            return password_hash == hash_value
        except:
            return False
    
    def register_user(self, username, email, password, role="user"):
        """Register a new user"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            password_hash = self.hash_password(password)
            cursor.execute('''
                INSERT INTO users (username, email, password_hash, role)
                VALUES (?, ?, ?, ?)
            ''', (username, email, password_hash, role))
            
            conn.commit()
            return True, "User registered successfully!"
        except sqlite3.IntegrityError:
            return False, "Username or email already exists!"
        except Exception as e:
            return False, f"Registration failed: {str(e)}"
        finally:
            conn.close()
    
    def login_user(self, username, password):
        """Login user and create session"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, username, email, password_hash, role FROM users 
            WHERE username = ? OR email = ?
        ''', (username, username))
        
        user = cursor.fetchone()
        
        if user and self.verify_password(password, user[3]):
            # Create session token
            session_token = secrets.token_urlsafe(32)
            expires_at = datetime.now() + timedelta(hours=24)
            
            cursor.execute('''
                INSERT INTO user_sessions (user_id, session_token, expires_at)
                VALUES (?, ?, ?)
            ''', (user[0], session_token, expires_at))
            
            # Update last login
            cursor.execute('''
                UPDATE users SET last_login = CURRENT_TIMESTAMP WHERE id = ?
            ''', (user[0],))
            
            conn.commit()
            conn.close()
            
            return True, {
                'id': user[0],
                'username': user[1],
                'email': user[2],
                'role': user[4],
                'session_token': session_token
            }
        else:
            conn.close()
            return False, "Invalid username or password!"
    
    def verify_session(self, session_token):
        """Verify session token and return user info"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT u.id, u.username, u.email, u.role, s.expires_at
            FROM users u
            JOIN user_sessions s ON u.id = s.user_id
            WHERE s.session_token = ? AND s.expires_at > CURRENT_TIMESTAMP
        ''', (session_token,))
        
        user = cursor.fetchone()
        conn.close()
        
        if user:
            return True, {
                'id': user[0],
                'username': user[1],
                'email': user[2],
                'role': user[3]
            }
        else:
            return False, None
    
    def logout_user(self, session_token):
        """Logout user by removing session"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            DELETE FROM user_sessions WHERE session_token = ?
        ''', (session_token,))
        
        conn.commit()
        conn.close()
    
    def save_simulation(self, user_id, simulation_type, parameters, results):
        """Save simulation data for user"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO simulation_history (user_id, simulation_type, parameters, results)
            VALUES (?, ?, ?, ?)
        ''', (user_id, simulation_type, str(parameters), str(results)))
        
        conn.commit()
        conn.close()
    
    def get_user_simulations(self, user_id, limit=10):
        """Get user's simulation history"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT simulation_type, parameters, results, created_at
            FROM simulation_history
            WHERE user_id = ?
            ORDER BY created_at DESC
            LIMIT ?
        ''', (user_id, limit))
        
        simulations = cursor.fetchall()
        conn.close()
        
        return simulations
    
    def update_user_preferences(self, user_id, preferences):
        """Update user preferences"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            UPDATE users SET preferences = ? WHERE id = ?
        ''', (str(preferences), user_id))
        
        conn.commit()
        conn.close()

# Initialize auth manager
auth_manager = AuthManager()

def validate_email(email):
    """Simple email validation"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

def check_password_strength(password):
    """Check password strength and return feedback"""
    strength = 0
    feedback = []
    
    if len(password) >= 8:
        strength += 1
    else:
        feedback.append("At least 8 characters")
    
    if any(c.isupper() for c in password):
        strength += 1
    else:
        feedback.append("One uppercase letter")
    
    if any(c.islower() for c in password):
        strength += 1
    else:
        feedback.append("One lowercase letter")
    
    if any(c.isdigit() for c in password):
        strength += 1
    else:
        feedback.append("One number")
    
    if any(c in "!@#$%^&*()_+-=[]{}|;:,.<>?" for c in password):
        strength += 1
    else:
        feedback.append("One special character")
    
    return strength, feedback

def show_login_page():
    """Display user-friendly login/register page"""
    # Add custom CSS for authentication page
    st.markdown("""
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Orbitron:wght@400;500;600;700;900&family=Rajdhani:wght@300;400;500;600;700&display=swap');
        
        /* DARK FUTURISTIC AUTHENTICATION PAGE */
        body {
            background: linear-gradient(135deg, #0a0e27 0%, #050811 50%, #0a0e27 100%) !important;
            background-attachment: fixed !important;
        }
        
        .main, .block-container {
            background: transparent !important;
        }
        
        /* Tab Styling - Dark Futuristic */
        .stTabs [data-baseweb="tab-list"] {
            gap: 0.5rem;
            background: #151b2e;
            border-radius: 12px;
            padding: 0.5rem;
            border: 2px solid #1e2a3e;
            box-shadow: 0 4px 15px rgba(0, 0, 0, 0.5);
        }
        
        .stTabs [data-baseweb="tab"] {
            background: transparent;
            border-radius: 8px;
            padding: 0.75rem 1.5rem;
            font-weight: 600;
            font-size: 16px;
            font-family: 'Rajdhani', sans-serif;
            transition: all 0.3s ease;
            color: #b8c5d6 !important;
            border: 2px solid transparent;
        }
        
        .stTabs [aria-selected="true"] {
            background: linear-gradient(135deg, #00d4ff 0%, #0099cc 100%) !important;
            color: #ffffff !important;
            border: 2px solid #00d4ff !important;
            box-shadow: 0 0 20px rgba(0, 212, 255, 0.5) !important;
        }
        
        .stTabs [data-baseweb="tab"]:hover {
            background: rgba(0, 212, 255, 0.1);
            border-color: rgba(0, 212, 255, 0.3);
        }
        
        /* Form Styling - Dark */
        .stForm {
            background: linear-gradient(135deg, #151b2e 0%, #1a2332 100%);
            padding: 2rem;
            border-radius: 12px;
            border: 2px solid #00d4ff;
            box-shadow: 0 4px 20px rgba(0, 0, 0, 0.5), 0 0 20px rgba(0, 212, 255, 0.2);
            margin: 1rem 0;
        }
        
        /* Input Field Styling - Dark with WHITE TEXT */
        .stTextInput > div > div > input,
        .stTextArea > div > div > textarea {
            border-radius: 8px;
            border: 2px solid #1e2a3e !important;
            padding: 0.75rem;
            transition: all 0.3s ease;
            background-color: #151b2e !important;
            color: #ffffff !important;
            font-family: 'Rajdhani', sans-serif;
        }
        
        .stTextInput > div > div > input:focus,
        .stTextArea > div > div > textarea:focus {
            border-color: #00d4ff !important;
            box-shadow: 0 0 15px rgba(0, 212, 255, 0.4) !important;
            background-color: #1a2332 !important;
            color: #ffffff !important;
        }
        
        .stTextInput > div > div > input::placeholder,
        .stTextArea > div > div > textarea::placeholder {
            color: #6b7a8f !important;
        }
        
        /* Button Styling - Futuristic Neon with WHITE TEXT */
        .stButton > button,
        button[data-baseweb="button"] {
            border-radius: 8px !important;
            padding: 0.6rem 1.5rem !important;
            font-weight: 700 !important;
            font-size: 14px !important;
            font-family: 'Rajdhani', sans-serif !important;
            color: #ffffff !important;
            background: linear-gradient(135deg, #00d4ff 0%, #0099cc 100%) !important;
            border: 2px solid #00d4ff !important;
            transition: all 0.3s ease !important;
            box-shadow: 0 0 15px rgba(0, 212, 255, 0.4), 0 4px 10px rgba(0, 0, 0, 0.3) !important;
            text-transform: uppercase !important;
            letter-spacing: 0.5px !important;
            width: auto !important;
            min-width: 120px !important;
        }
        
        /* ALL button text elements - Force WHITE text */
        .stButton > button *,
        .stButton > button > *,
        .stButton > button > div,
        .stButton > button > div > *,
        .stButton > button > div > p,
        .stButton > button > div > span,
        .stButton > button > span,
        .stButton > button > p,
        button[data-baseweb="button"] *,
        button[data-baseweb="button"] > * {
            font-weight: 700 !important;
            color: #ffffff !important;
            font-size: 14px !important;
            opacity: 1 !important;
            visibility: visible !important;
            text-shadow: 0 0 10px rgba(255, 255, 255, 0.5) !important;
        }
        
        /* Primary buttons */
        .stButton > button[kind="primary"],
        button[data-baseweb="button"][kind="primary"] {
            background: linear-gradient(135deg, #00d4ff 0%, #0099cc 100%) !important;
            border: 2px solid #00d4ff !important;
        }
        
        .stButton > button[kind="primary"] *,
        button[data-baseweb="button"][kind="primary"] * {
            color: #ffffff !important;
        }
        
        /* Secondary buttons */
        .stButton > button[kind="secondary"],
        button[data-baseweb="button"][kind="secondary"] {
            background: #151b2e !important;
            color: #00d4ff !important;
            border: 2px solid #00d4ff !important;
        }
        
        .stButton > button[kind="secondary"] *,
        button[data-baseweb="button"][kind="secondary"] * {
            color: #00d4ff !important;
        }
        
        .stButton > button:hover,
        button[data-baseweb="button"]:hover {
            background: linear-gradient(135deg, #00ffff 0%, #00d4ff 100%) !important;
            box-shadow: 0 0 30px rgba(0, 212, 255, 0.8) !important;
            transform: translateY(-2px) !important;
        }
        
        .stButton > button:hover *,
        button[data-baseweb="button"]:hover * {
            color: #ffffff !important;
        }
        
        /* TEXT & BACKGROUND - WHITE on dark */
        div:not(.stButton):not(button), .main, .block-container, .stMarkdown {
            background-color: transparent !important;
        }
        
        /* ALL text - WHITE on dark background */
        p, span, label, h1, h2, h3, h4, h5, h6 {
            color: #ffffff !important;
            background-color: transparent !important;
            opacity: 1 !important;
            visibility: visible !important;
        }
        
        /* Normal paragraphs */
        p {
            color: #b8c5d6 !important;
            font-size: 16px !important;
            line-height: 1.7 !important;
            font-weight: 400 !important;
        }
        
        /* All labels - CYAN */
        label, .stCheckbox label, .stTextInput label, .stSelectbox label {
            color: #00d4ff !important;
            font-weight: 700 !important;
            font-size: 14px !important;
            font-family: 'Rajdhani', sans-serif;
        }
        
        /* Checkbox labels */
        .stCheckbox label, .stCheckbox label span {
            color: #ffffff !important;
        }
        
        /* Headings - NEON CYAN */
        h1, h2, h3, h4, h5, h6 {
            color: #00d4ff !important;
            font-family: 'Orbitron', sans-serif;
            text-shadow: 0 0 15px rgba(0, 212, 255, 0.5);
        }
        
        /* Markdown */
        .stMarkdown {
            background-color: transparent !important;
        }
        .stMarkdown p, .stMarkdown span, .stMarkdown div {
            color: #ffffff !important;
        }
        
        /* Info boxes - Futuristic */
        .stInfo { 
            background: linear-gradient(135deg, rgba(0, 212, 255, 0.1) 0%, rgba(0, 212, 255, 0.05) 100%) !important;
            border: 2px solid #00d4ff !important;
            box-shadow: 0 0 15px rgba(0, 212, 255, 0.3) !important;
        }
        .stInfo p, .stInfo span { color: #00d4ff !important; }
        
        .stSuccess { 
            background: linear-gradient(135deg, rgba(0, 255, 136, 0.1) 0%, rgba(0, 255, 136, 0.05) 100%) !important;
            border: 2px solid #00ff88 !important;
            box-shadow: 0 0 15px rgba(0, 255, 136, 0.3) !important;
        }
        .stSuccess p, .stSuccess span { color: #00ff88 !important; }
        
        .stWarning { 
            background: linear-gradient(135deg, rgba(255, 170, 0, 0.1) 0%, rgba(255, 170, 0, 0.05) 100%) !important;
            border: 2px solid #ffaa00 !important;
            box-shadow: 0 0 15px rgba(255, 170, 0, 0.3) !important;
        }
        .stWarning p, .stWarning span { color: #ffaa00 !important; }
        
        .stError { 
            background: linear-gradient(135deg, rgba(255, 51, 102, 0.1) 0%, rgba(255, 51, 102, 0.05) 100%) !important;
            border: 2px solid #ff3366 !important;
            box-shadow: 0 0 15px rgba(255, 51, 102, 0.3) !important;
        }
        .stError p, .stError span { color: #ff3366 !important; }
        
        /* Widget labels */
        [data-testid="stWidgetLabel"] {
            color: #00d4ff !important;
            font-weight: 700 !important;
            font-family: 'Rajdhani', sans-serif;
        }
        
        /* Selectbox Styling */
        .stSelectbox > div > div {
            border-radius: 8px;
            border: 2px solid #1e2a3e !important;
            background-color: #151b2e !important;
            color: #ffffff !important;
        }
        
        .stSelectbox > div > div > div {
            color: #ffffff !important;
        }
    </style>
    """, unsafe_allow_html=True)
    
    # Futuristic Dark Header
    st.markdown("""
    <div style="text-align: center; padding: 3rem 2rem; 
                background: linear-gradient(135deg, #0a0e27 0%, #151b2e 50%, #0a0e27 100%); 
                border-radius: 16px; margin-bottom: 3rem; 
                border: 2px solid #00d4ff;
                box-shadow: 0 8px 30px rgba(0, 0, 0, 0.5), 0 0 40px rgba(0, 212, 255, 0.3);">
        <h1 style="color: #00d4ff; margin: 0; font-size: 3.5rem; font-weight: 900; 
                   text-shadow: 0 0 30px rgba(0, 212, 255, 0.8), 0 0 60px rgba(0, 212, 255, 0.4);
                   font-family: 'Orbitron', sans-serif;">
            ⚡ THORIUM GENAI
        </h1>
        <p style="color: #b8c5d6; margin: 1rem 0 0 0; font-size: 1.5rem; font-weight: 600;
                   font-family: 'Rajdhani', sans-serif;">
            India's Clean Energy Future
        </p>
        <p style="color: #6b7a8f; margin: 0.5rem 0 0 0; font-size: 1.1rem;">
            Access AI-powered insights, simulations, and analytics
        </p>
    </div>
    """, unsafe_allow_html=True)
    
    # Platform Info Cards - Dark Futuristic
    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown("""
        <div style="background: linear-gradient(135deg, #151b2e 0%, #1a2332 100%); padding: 1.5rem; 
                    border-radius: 12px; text-align: center; border: 2px solid #00d4ff; 
                    box-shadow: 0 4px 20px rgba(0, 0, 0, 0.5), 0 0 20px rgba(0, 212, 255, 0.2);">
            <div style="font-size: 2.5rem; font-weight: 900; color: #00d4ff; margin-bottom: 0.5rem;
                        text-shadow: 0 0 20px rgba(0, 212, 255, 0.8); font-family: 'Orbitron', sans-serif;">360,000</div>
            <div style="font-size: 1rem; color: #b8c5d6; font-weight: 600; font-family: 'Rajdhani', sans-serif;">Tons of Thorium Reserves</div>
        </div>
        """, unsafe_allow_html=True)
    with col2:
        st.markdown("""
        <div style="background: linear-gradient(135deg, #151b2e 0%, #1a2332 100%); padding: 1.5rem; 
                    border-radius: 12px; text-align: center; border: 2px solid #00ff88; 
                    box-shadow: 0 4px 20px rgba(0, 0, 0, 0.5), 0 0 20px rgba(0, 255, 136, 0.2);">
            <div style="font-size: 2.5rem; font-weight: 900; color: #00ff88; margin-bottom: 0.5rem;
                        text-shadow: 0 0 20px rgba(0, 255, 136, 0.8); font-family: 'Orbitron', sans-serif;">70%</div>
            <div style="font-size: 1rem; color: #b8c5d6; font-weight: 600; font-family: 'Rajdhani', sans-serif;">Less Nuclear Waste</div>
        </div>
        """, unsafe_allow_html=True)
    with col3:
        st.markdown("""
        <div style="background: linear-gradient(135deg, #151b2e 0%, #1a2332 100%); padding: 1.5rem; 
                    border-radius: 12px; text-align: center; border: 2px solid #ffaa00; 
                    box-shadow: 0 4px 20px rgba(0, 0, 0, 0.5), 0 0 20px rgba(255, 170, 0, 0.2);">
            <div style="font-size: 2.5rem; font-weight: 900; color: #ffaa00; margin-bottom: 0.5rem;
                        text-shadow: 0 0 20px rgba(255, 170, 0, 0.8); font-family: 'Orbitron', sans-serif;">2035</div>
            <div style="font-size: 1rem; color: #b8c5d6; font-weight: 600; font-family: 'Rajdhani', sans-serif;">Target Deployment</div>
        </div>
        """, unsafe_allow_html=True)
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    # Login/Register Tabs with better styling
    tab1, tab2 = st.tabs(["🔑 *Login", "📝 **Create Account*"])
    
    with tab1:
        st.markdown("""
        <div style="background: linear-gradient(135deg, #151b2e 0%, #1a2332 100%); padding: 2rem; 
                    border-radius: 12px; border: 2px solid #00d4ff; 
                    box-shadow: 0 4px 20px rgba(0, 0, 0, 0.5), 0 0 20px rgba(0, 212, 255, 0.2); margin-bottom: 1rem;">
            <h2 style="color: #00d4ff; margin-top: 0; font-family: 'Orbitron', sans-serif; 
                       text-shadow: 0 0 15px rgba(0, 212, 255, 0.5);">WELCOME BACK!</h2>
            <p style="color: #b8c5d6; font-family: 'Rajdhani', sans-serif;">Sign in to access your dashboard and continue exploring thorium energy solutions.</p>
        </div>
        """, unsafe_allow_html=True)
        
        with st.form("login_form", clear_on_submit=False):
            username = st.text_input(
                "👤 Username or Email", 
                placeholder="Enter your username or email address",
                help="You can use either your username or email to login",
                key="login_username"
            )
            password = st.text_input(
                "🔒 Password", 
                type="password",
                placeholder="Enter your password",
                help="Enter your account password",
                key="login_password"
            )
            
            remember_me = st.checkbox("Remember me", key="remember_me", help="Keep me logged in for 30 days")
            
            if st.form_submit_button("🔓 Login", type="primary", use_container_width=False):
                    if username and password:
                        with st.spinner("🔐 Authenticating..."):
                            success, result = auth_manager.login_user(username, password)
                            if success:
                                st.session_state.authenticated = True
                                st.session_state.user_info = result
                                if remember_me:
                                    st.session_state.remember_user = True
                                
                                # Success animation
                                st.balloons()
                                st.success("✅ Login successful! Redirecting to dashboard...")
                                time.sleep(1.5)
                                st.rerun()
                            else:
                                st.error(f"❌ {result}")
                    else:
                        st.warning("⚠ Please fill in all fields")
        
        # Quick demo option
        st.markdown("---")
        st.markdown("💡 New to Thorium GenAI?** [Create an account](#) or explore our features below.")
    
    with tab2:
        st.markdown("""
        <div style="background: linear-gradient(135deg, #151b2e 0%, #1a2332 100%); padding: 2rem; 
                    border-radius: 12px; border: 2px solid #00d4ff; 
                    box-shadow: 0 4px 20px rgba(0, 0, 0, 0.5), 0 0 20px rgba(0, 212, 255, 0.2); margin-bottom: 1rem;">
            <h2 style="color: #00d4ff; margin-top: 0; font-family: 'Orbitron', sans-serif; 
                       text-shadow: 0 0 15px rgba(0, 212, 255, 0.5);">JOIN THORIUM GENAI</h2>
            <p style="color: #b8c5d6; font-family: 'Rajdhani', sans-serif;">Create your free account to start exploring India's clean energy future.</p>
        </div>
        """, unsafe_allow_html=True)
        
        with st.form("register_form", clear_on_submit=False):
            username = st.text_input(
                "👤 Username", 
                placeholder="Choose a unique username",
                help="This will be your display name",
                key="reg_username"
            )
            email = st.text_input(
                "📧 Email Address", 
                placeholder="your.email@example.com",
                help="We'll never share your email",
                key="reg_email"
            )
            
            password = st.text_input(
                "🔒 Password", 
                type="password",
                placeholder="Create a strong password",
                help="Use at least 8 characters with mix of letters, numbers, and symbols",
                key="reg_password"
            )
            
            # Password strength indicator
            if password:
                strength, feedback = check_password_strength(password)
                if strength < 3:
                    st.warning(f"⚠ Weak password. Add: {', '.join(feedback[:2])}")
                elif strength < 5:
                    st.info(f"💪 Good password. Consider: {', '.join(feedback[:1]) if feedback else 'Strong password!'}")
                else:
                    st.success("✅ Strong password!")
            
            confirm_password = st.text_input(
                "🔒 Confirm Password", 
                type="password",
                placeholder="Re-enter your password",
                key="reg_confirm_password"
            )
            
            if confirm_password and password != confirm_password:
                st.error("❌ Passwords do not match!")
            
            role = st.selectbox(
                "🎭 Select Your Role",
                ["user", "researcher", "admin"],
                help="Choose the role that best describes you",
                key="reg_role"
            )
            
            col1, col2 = st.columns([1, 1])
            with col1:
                terms = st.checkbox("I agree to the Terms & Conditions", key="terms_checkbox")
            with col2:
                st.markdown("<br>", unsafe_allow_html=True)
                submit = st.form_submit_button("✨ Create Account", type="primary", use_container_width=False)
            
            if submit:
                # Validation
                errors = []
                if not username or len(username) < 3:
                    errors.append("Username must be at least 3 characters")
                if not email or not validate_email(email):
                    errors.append("Please enter a valid email address")
                if not password or len(password) < 8:
                    errors.append("Password must be at least 8 characters")
                if password != confirm_password:
                    errors.append("Passwords do not match")
                if not terms:
                    errors.append("Please accept the Terms & Conditions")
                
                if errors:
                    for error in errors:
                        st.error(f"❌ {error}")
                else:
                    with st.spinner("🔄 Creating your account..."):
                        success, message = auth_manager.register_user(username, email, password, role)
                        if success:
                            st.success(f"✅ {message}")
                            st.info("🎉 Account created successfully! You can now login with your credentials.")
                            time.sleep(2)
                            # Switch to login tab
                            st.session_state.show_login_tab = True
                            st.rerun()
                        else:
                            st.error(f"❌ {message}")
        
        st.markdown("---")
        st.markdown("🔐 Already have an account?** [Login here](#) to access your dashboard.")

def check_auth():
    """Check if user is authenticated"""
    if 'authenticated' not in st.session_state:
        st.session_state.authenticated = False
    
    if not st.session_state.authenticated:
        show_login_page()
        return False
    
    return True

def show_logout_button():
    """Show professional logout button in sidebar"""
    st.markdown("---")
    st.markdown("### 🚪 Account")
    if st.button("🚪 Logout", use_container_width=True, help="Sign out of your account"):
        if 'user_info' in st.session_state and 'session_token' in st.session_state.user_info:
            auth_manager.logout_user(st.session_state.user_info['session_token'])
        st.session_state.authenticated = False
        st.session_state.user_info = None
        st.session_state.remember_user = False
        st.success("👋 Logged out successfully! Thank you for using Thorium GenAI.")
        time.sleep(1)
        st.rerun()

def get_current_user():
    """Get current user information"""
    if st.session_state.authenticated and 'user_info' in st.session_state:
        return st.session_state.user_info
    return None

def require_role(required_role):
    """Decorator to require specific role"""
    def decorator(func):
        def wrapper(*args, **kwargs):
            user = get_current_user()
            if not user or user['role'] != required_role:
                st.error(f"Access denied. Required role: {required_role}")
                return
            return func(*args, **kwargs)
        return wrapper
    return decorator
