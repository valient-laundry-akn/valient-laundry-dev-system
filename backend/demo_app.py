import os 
import sys
import tempfile
from datetime import datetime
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv
from postgrest.exceptions import APIError
from streamlit.errors import StreamlitSecretNotFoundError
from supabase_auth.errors import AuthApiError

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.demo_config import (
    STAGING_SUPABASE_URL,
    get_demo_config_value,
    is_staging_supabase_url,
)


LOGO_PATH = PROJECT_ROOT / "backend" / "assets" / "valient-logo.jpeg"
load_dotenv(PROJECT_ROOT / ".env.staging", override=True)

try:
    cloud_secrets = dict(st.secrets)
except StreamlitSecretNotFoundError:
    cloud_secrets = {}

for setting_name in (
    "SUPABASE_URL",
    "SUPABASE_PUBLISHABLE_KEY",
    "SUPABASE_ANON_KEY",
):
    setting_value = get_demo_config_value(setting_name, os.environ, cloud_secrets)
    if setting_value:
        os.environ[setting_name] = setting_value

st.set_page_config(page_title="Demo Valient Laundry", layout="wide")
st.markdown(
    """
    <style>
    [data-testid="stAppViewContainer"] {
        background:
            radial-gradient(circle at 4% 5%, rgba(49, 214, 165, 0.10) 0, transparent 28rem),
            radial-gradient(circle at 96% 90%, rgba(0, 177, 216, 0.08) 0, transparent 26rem),
            #0d1724;
        color: #f4f7fb;
        color-scheme: dark;
    }
    [data-testid="stHeader"] { background: transparent; }
    [data-testid="stAppDeployButton"],
    [data-testid="stToolbar"] { display: none !important; }
    .block-container {
        max-width: 1180px;
        padding: 1.7rem 2.2rem 3rem;
    }
    [data-testid="stHorizontalBlock"]:has(.welcome-copy) {
        align-items: stretch;
    }
    [data-testid="stColumn"]:has(.welcome-copy) {
        padding: 1.5rem 1.75rem !important;
        border: 1px solid #2c4054;
        border-radius: 28px;
        background: linear-gradient(145deg, #17283b 0%, #111e2c 100%);
        box-shadow: 0 18px 48px rgba(0, 0, 0, 0.18);
    }
    [data-testid="stColumn"]:has(.welcome-copy) [data-testid="stImage"] img {
        width: 230px !important;
        height: 132px !important;
        object-fit: cover;
        object-position: center 52%;
        border-radius: 14px;
    }
    .welcome-kicker {
        margin: 0.5rem 0 0.75rem;
        color: #42d8b0 !important;
        font-size: 0.76rem;
        font-weight: 800;
        letter-spacing: 0.13em;
        text-transform: uppercase;
    }
    .welcome-copy h1 {
        margin: 0;
        color: #f4f7fb !important;
        font-size: clamp(2rem, 3.4vw, 3.1rem);
        font-weight: 850;
        letter-spacing: -0.055em;
        line-height: 1.05;
    }
    .welcome-copy p {
        max-width: 42rem;
        margin: 0.8rem 0 0;
        color: #b6c3d1 !important;
        font-size: 1rem;
        line-height: 1.45;
    }
    .demo-steps {
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 0.75rem;
        margin-top: 1.5rem;
    }
    .demo-step {
        min-height: 116px;
        padding: 1rem;
        border: 1px solid #2d4156;
        border-radius: 16px;
        background: #1a2a3d;
    }
    .demo-step span {
        display: block;
        margin-bottom: 0.55rem;
        color: #42d8b0;
        font-size: 0.76rem;
        font-weight: 850;
        letter-spacing: 0.08em;
    }
    .demo-step strong {
        display: block;
        color: #f3f7fa;
        font-size: 0.92rem;
    }
    .demo-step small {
        display: block;
        margin-top: 0.35rem;
        color: #b2bfce;
        font-size: 0.78rem;
        line-height: 1.35;
    }
    .login-title {
        margin: 0.4rem 0 0.25rem;
        color: #f3f7fb;
        font-size: 1.45rem;
        font-weight: 800;
        letter-spacing: -0.04em;
    }
    .staging-pill {
        display: inline-flex;
        align-items: center;
        gap: 0.45rem;
        margin: 0 0 0.8rem;
        padding: 0.45rem 0.8rem;
        border: 1px solid #31566a;
        border-radius: 999px;
        background: #183143;
        color: #72d9e7 !important;
        font-size: 0.82rem;
        font-weight: 750;
    }
    [data-testid="stForm"] {
        padding: 1.35rem;
        border: 1px solid #314459;
        border-radius: 22px;
        background: #172638;
        box-shadow: 0 18px 44px rgba(0, 0, 0, 0.20);
    }
    [data-testid="stAppViewContainer"] h1,
    [data-testid="stAppViewContainer"] h2,
    [data-testid="stAppViewContainer"] h3,
    [data-testid="stAppViewContainer"] p,
    [data-testid="stAppViewContainer"] label,
    [data-testid="stMarkdownContainer"] p,
    [data-testid="stMarkdownContainer"] h1,
    [data-testid="stMarkdownContainer"] h2,
    [data-testid="stMarkdownContainer"] h3,
    [data-testid="stCaptionContainer"] p,
    [data-testid="stWidgetLabel"],
    [data-testid="stWidgetLabel"] p,
    [data-testid="stAlert"] p {
        color: #f4f7fb !important;
    }
    [data-testid="stMarkdownContainer"] p.welcome-kicker {
        color: #42d8b0 !important;
    }
    [data-testid="stMarkdownContainer"] .welcome-copy p {
        color: #b6c3d1 !important;
    }
    [data-testid="stTextInput"] div[data-baseweb="input"],
    [data-testid="stTextInputRootElement"] {
        border: 1px solid #34495f !important;
        border-radius: 12px !important;
        background: #101c2a !important;
        box-shadow: none !important;
    }
    [data-testid="stTextInput"] div[data-baseweb="input"]:focus-within,
    [data-testid="stTextInputRootElement"]:focus-within {
        border-color: #42d8b0 !important;
        box-shadow: 0 0 0 3px rgba(66, 216, 176, 0.18) !important;
    }
    [data-testid="stTextInput"] input {
        border: 0 !important;
        outline: 0 !important;
        background: transparent !important;
        box-shadow: none !important;
        color: #f4f7fb !important;
    }
    [data-testid="stTextInput"] button {
        border: 0 !important;
        background: transparent !important;
        box-shadow: none !important;
        color: #53617b !important;
    }
    [data-testid="stNumberInput"] input,
    [data-testid="stSelectbox"] div[data-baseweb="select"] > div {
        border: 1px solid #34495f !important;
        border-radius: 12px !important;
        background: #101c2a !important;
        color: #f4f7fb !important;
    }
    [data-testid="stTextInput"] input::placeholder {
        color: #8d9bad !important;
        opacity: 1;
    }
    [data-testid="InputInstructions"] {
        left: 0 !important;
        right: 0 !important;
        width: auto !important;
        text-align: center !important;
        font-size: 0.875rem !important;
        font-weight: 600 !important;
        line-height: 1.25 !important;
        color: #a6b5c6 !important;
        transform: translateY(-50%);
        pointer-events: none;
        animation: fade-input-instruction 1.8s ease-out forwards;
    }
    @keyframes fade-input-instruction {
        0%, 35% { opacity: 1; }
        100% { opacity: 0; }
    }
    [data-testid="InputInstructions"] span {
        display: none !important;
    }
    [data-testid="InputInstructions"]::after {
        content: "Tekan Enter untuk melanjutkan";
        color: inherit !important;
        font-size: 0.875rem !important;
    }
    [data-testid="stTextInput"]:has(input[type="password"]) [data-testid="InputInstructions"] {
        right: -32px !important;
    }
    .stButton > button,
    [data-testid="stFormSubmitButton"] button,
    button[kind="primary"] {
        min-height: 2.8rem;
        border: 0;
        border-radius: 999px;
        background: #31d6a5 !important;
        color: #08251f !important;
        font-weight: 750;
        box-shadow: none !important;
        width: 100%;
        transition: transform 120ms ease, background 120ms ease;
    }
    [data-testid="stFormSubmitButton"] button *,
    button[kind="primary"] * {
        color: #08251f !important;
    }
    .stButton > button:hover,
    [data-testid="stFormSubmitButton"] button:hover,
    button[kind="primary"]:hover {
        border: 0;
        background: #55e1b6 !important;
        color: #08251f !important;
        transform: translateY(-1px);
    }
    [data-testid="stAlert"] { border-radius: 16px; }
    h2, h3 { letter-spacing: -0.04em; }
    .app-topbar {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 1rem;
        margin-bottom: 1.2rem;
        padding: 0.85rem 1rem;
        border-bottom: 1px solid #27394b;
        color: #f4f7fb;
    }
    .app-topbar-title {
        font-size: 1.05rem;
        font-weight: 750;
    }
    .role-badge {
        padding: 0.35rem 0.65rem;
        border: 1px solid #385267;
        border-radius: 999px;
        background: #1b2b3d;
        color: #7edce8;
        font-size: 0.7rem;
        font-weight: 800;
        letter-spacing: 0.1em;
    }
    .screen-title {
        margin: 0 0 0.25rem;
        color: #f4f7fb;
        font-size: clamp(1.7rem, 3vw, 2.3rem);
        font-weight: 800;
        letter-spacing: -0.05em;
    }
    .screen-subtitle {
        margin: 0 0 1.2rem;
        color: #aab8c8;
    }
    [data-testid="stVerticalBlockBorderWrapper"] {
        border-color: #30455a !important;
        border-radius: 18px !important;
        background: #172638 !important;
    }
    [data-testid="stCameraInput"] button,
    [data-testid="stFileUploader"] section {
        border-color: #34495f !important;
    }
    @media (max-width: 900px) {
        .block-container { padding: 1rem 1rem 2rem; }
        [data-testid="stColumn"]:has(.welcome-copy) {
            padding: 1.25rem !important;
        }
    }
    @media (max-width: 700px) {
        .block-container { padding: 0.75rem 0.7rem 1.5rem; }
        .demo-steps { grid-template-columns: 1fr; }
        [data-testid="stHorizontalBlock"]:has(.welcome-copy)
        > [data-testid="stColumn"]:nth-child(2) {
            order: -1;
        }
        .demo-step { min-height: 0; padding: 0.85rem; }
        [data-testid="stColumn"]:has(.welcome-copy) {
            padding: 1rem !important;
            border-radius: 20px;
        }
        [data-testid="stColumn"]:has(.welcome-copy) [data-testid="stImage"] img {
            width: 185px !important;
            height: 106px !important;
        }
        [data-testid="stForm"] { padding: 1rem; }
        .app-topbar { padding: 0.65rem 0.2rem; }
    }
    </style>
    """,
    unsafe_allow_html=True,
)

supabase_url = get_demo_config_value(
    "SUPABASE_URL",
    os.environ,
    cloud_secrets,
)
publishable_key = get_demo_config_value(
    "SUPABASE_PUBLISHABLE_KEY",
    os.environ,
    cloud_secrets,
) or get_demo_config_value(
    "SUPABASE_ANON_KEY",
    os.environ,
    cloud_secrets,
)

if not is_staging_supabase_url(supabase_url):
    st.error(
        "Demo dihentikan demi keamanan. Pastikan berkas .env.staging berisi "
        "alamat proyek uji yang benar."
    )
    st.stop()

if not publishable_key or publishable_key.startswith("PASTE_"):
    st.error(
        "Masukkan kunci publik Supabase proyek uji pada berkas .env.staging."
    )
    st.stop()

if "staff_session" not in st.session_state:
    intro_panel, login_panel = st.columns([1.2, 0.8], gap="large")
    with intro_panel:
        st.image(str(LOGO_PATH), width=230)
        st.markdown(
            """
            <div class="welcome-copy">
                <p class="welcome-kicker">DEMO OPERASIONAL</p>
                <h1>Laundry beres,<br>waktumu balik.</h1>
                <p>Lihat alur kerja Valient Laundry untuk Admin Pengelola dan
                Kurir. Halaman ini khusus untuk simulasi, terpisah dari
                situs utama.</p>
                <div class="demo-steps">
                    <article class="demo-step">
                        <span>01 · MASUK</span>
                        <strong>Akun Admin atau Kurir</strong>
                        <small>Masuk dengan akun demo sesuai peran.</small>
                    </article>
                    <article class="demo-step">
                        <span>02 · PENUGASAN</span>
                        <strong>Admin kelola pesanan</strong>
                        <small>Buat pesanan contoh dan tugaskan penjemputan.</small>
                    </article>
                    <article class="demo-step">
                        <span>03 · ANTAR</span>
                        <strong>Kurir jalankan tugas</strong>
                        <small>Lihat antrean, hubungi pelanggan, dan unggah bukti.</small>
                    </article>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with login_panel:
        st.markdown(
            '<div class="staging-pill">LINGKUNGAN DEMO</div>',
            unsafe_allow_html=True,
        )
        with st.form("staff_login"):
            st.markdown(
                '<div class="login-title">Masuk ke dashboard</div>',
                unsafe_allow_html=True,
            )
            st.caption("Gunakan akun Admin atau Kurir demo.")
            email = st.text_input("Alamat email")
            password = st.text_input("Kata sandi", type="password")
            login_submitted = st.form_submit_button(
                "Masuk ke dashboard",
                type="primary",
                use_container_width=True,
            )

    if login_submitted:
        if not email.strip() or not password:
            st.error("Masukkan alamat email dan kata sandi.")
        else:
            try:
                from backend.dispatch_service import sign_in_staff

                staff_session = sign_in_staff(email.strip(), password)
                st.session_state["staff_session"] = staff_session
                st.rerun()
            except (
                APIError,
                AuthApiError,
                PermissionError,
                RuntimeError,
            ) as exc:
                st.error(f"Gagal masuk: {exc}")

    st.stop()

staff_session = st.session_state["staff_session"]
from backend.demo_views import render_staff_dashboard

render_staff_dashboard(staff_session)
