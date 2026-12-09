import os
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv
from postgrest.exceptions import APIError
from supabase_auth.errors import AuthApiError

from backend.demo_config import is_staging_supabase_url
from backend.demo_theme import inject_css, render_header
from backend.i18n import t


PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env.staging", override=True)

st.session_state.setdefault("ui_lang", "id")
st.set_page_config(page_title=t("page_title"), layout="wide")
inject_css()

supabase_url = os.getenv("SUPABASE_URL", "")
publishable_key = os.getenv("SUPABASE_PUBLISHABLE_KEY") or os.getenv(
    "SUPABASE_ANON_KEY", ""
)

if not is_staging_supabase_url(supabase_url):
    render_header()
    st.error(t("err_unsafe"))
    st.stop()

if not publishable_key or publishable_key.startswith("PASTE_"):
    render_header()
    st.error(t("err_missing_key"))
    st.stop()


def _sign_out() -> None:
    st.session_state.pop("staff_session", None)
    st.session_state.pop("courier_selected_task_id", None)
    st.rerun()


if "staff_session" not in st.session_state:
    render_header()
    intro_panel, login_panel = st.columns([1.2, 0.8], gap="large")
    with intro_panel:
        with st.container(key="hero"):
            st.markdown(
                f"""
                <p class="hero-kicker">{t("hero_kicker")}</p>
                <h1 class="hero-title">{t("hero_title")}</h1>
                <p class="hero-body">{t("hero_body")}</p>
                <div class="hero-steps">
                    <article class="hero-step">
                        <span>{t("step1_tag")}</span>
                        <strong>{t("step1_title")}</strong>
                        <small>{t("step1_desc")}</small>
                    </article>
                    <article class="hero-step">
                        <span>{t("step2_tag")}</span>
                        <strong>{t("step2_title")}</strong>
                        <small>{t("step2_desc")}</small>
                    </article>
                    <article class="hero-step">
                        <span>{t("step3_tag")}</span>
                        <strong>{t("step3_title")}</strong>
                        <small>{t("step3_desc")}</small>
                    </article>
                </div>
                """,
                unsafe_allow_html=True,
            )

    with login_panel:
        st.markdown(
            f'<div class="env-pill">{t("env_pill")}</div>',
            unsafe_allow_html=True,
        )
        with st.form("staff_login"):
            st.markdown(
                f'<div class="login-title">{t("login_title")}</div>',
                unsafe_allow_html=True,
            )
            st.caption(t("login_caption"))
            email = st.text_input(t("email"))
            password = st.text_input(t("password"), type="password")
            login_submitted = st.form_submit_button(
                t("login_button"),
                type="primary",
                use_container_width=True,
            )

    if login_submitted:
        if not email.strip() or not password:
            st.error(t("login_missing"))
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
                st.error(t("login_failed", error=exc))

    st.stop()

staff_session = st.session_state["staff_session"]
from backend.demo_views import render_staff_dashboard

render_staff_dashboard(staff_session, _sign_out)
