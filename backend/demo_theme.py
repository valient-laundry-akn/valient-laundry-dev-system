"""Look and feel for the staff demo: stylesheet, logo, header and status chips."""

from __future__ import annotations

from html import escape
from pathlib import Path

import streamlit as st
from PIL import Image, ImageChops

from backend.i18n import render_language_switch, t

LOGO_PATH = Path(__file__).resolve().parent / "assets" / "valient-logo.jpeg"

# Chip colours: (background, text). Text colours keep at least 4.5:1 contrast.
STATUS_CHIP_COLORS = {
    "Awaiting pickup": ("#FFF1D6", "#7A4A00"),
    "Awaiting drop-off": ("#FFF1D6", "#7A4A00"),
    "On the way to pickup": ("#DCEEFF", "#0B4F8A"),
    "On the way to customer": ("#DCEEFF", "#0B4F8A"),
    "Picked up": ("#D9F3F8", "#0B5563"),
    "At branch": ("#D9F3F8", "#0B5563"),
    "Processing": ("#E8E3FF", "#43318F"),
    "Ready for delivery": ("#D8F5E6", "#0C5B34"),
    "Delivered": ("#DDF2D4", "#25590F"),
}
DEFAULT_CHIP = ("#E9EEF3", "#34475A")

APP_CSS = """
<style>
[data-testid="stHeader"] { background: transparent; }
[data-testid="stAppDeployButton"],
[data-testid="stToolbar"] { display: none !important; }
.block-container { max-width: 1120px; padding: 1.2rem 1.6rem 3rem; }

/* Header */
.st-key-app-header {
    padding: 0.7rem 1rem;
    border: 1px solid #D6E4EF;
    border-radius: 18px;
    background: #FFFFFF;
    box-shadow: 0 2px 10px rgba(11, 37, 64, 0.05);
    align-items: center;
}
.st-key-app-header [data-testid="stImage"] img { border-radius: 8px; }
.role-badge {
    display: inline-block;
    padding: 0.28rem 0.7rem;
    border-radius: 999px;
    background: #0B2540;
    color: #FFFFFF;
    font-size: 0.7rem;
    font-weight: 800;
    letter-spacing: 0.1em;
}
.header-title { color: #0B2540; font-size: 1.02rem; font-weight: 750; }
.header-user { color: #4A6075; font-size: 0.85rem; }

/* Language switch sits at the right edge of the header */
.st-key-app-header [data-testid="stElementContainer"]:has([data-testid="stButtonGroup"]) { margin-left: auto; }
[data-testid="stButtonGroup"] button { min-height: 2.1rem; font-weight: 650; }

/* Screens */
.screen-title {
    margin: 1.2rem 0 0.2rem;
    color: #0B2540;
    font-size: clamp(1.6rem, 3vw, 2.1rem);
    font-weight: 800;
    letter-spacing: -0.03em;
}
.screen-subtitle { margin: 0 0 1.1rem; color: #4A6075; }

/* Cards, forms and metrics */
[data-testid="stVerticalBlockBorderWrapper"]:not(.st-key-app-header),
[data-testid="stForm"] {
    border-color: #D6E4EF !important;
    border-radius: 16px !important;
    background: #FFFFFF;
}
[data-testid="stForm"] { padding: 1.25rem; box-shadow: 0 8px 28px rgba(11, 37, 64, 0.07); }
[data-testid="stMetric"] {
    padding: 0.8rem 1rem;
    border: 1px solid #D6E4EF;
    border-radius: 14px;
    background: #FFFFFF;
}
[data-testid="stHorizontalBlock"]:has([data-testid="stMetric"]) { flex-direction: row !important; flex-wrap: nowrap !important; }
[data-testid="stColumn"]:has([data-testid="stMetric"]) { flex: 1 1 0 !important; min-width: 0 !important; width: auto !important; }
[data-testid="stMetricLabel"] p { color: #4A6075; font-weight: 650; }
[data-testid="stMetricValue"] { color: #0B2540; font-weight: 800; }
[data-testid="InputInstructions"] { display: none !important; }
.stButton > button, [data-testid="stFormSubmitButton"] button, a[data-testid="stLinkButton"] {
    border-radius: 12px;
    font-weight: 700;
    min-height: 2.8rem;
}

/* Status chips */
.status-chip {
    display: inline-block;
    padding: 0.28rem 0.75rem;
    border-radius: 999px;
    font-size: 0.8rem;
    font-weight: 700;
}

/* Login screen */
.st-key-hero {
    padding: 1.6rem 1.8rem;
    border-radius: 24px;
    background: linear-gradient(150deg, #FFFFFF 0%, #E6F6FD 100%);
    border: 1px solid #CFE6F3;
}
.hero-kicker {
    margin: 1rem 0 0.6rem;
    color: #0B74A8;
    font-size: 0.76rem;
    font-weight: 800;
    letter-spacing: 0.13em;
}
.hero-title {
    margin: 0;
    color: #0B2540;
    font-size: clamp(2rem, 3.4vw, 3rem);
    font-weight: 850;
    letter-spacing: -0.045em;
    line-height: 1.05;
}
.hero-body { max-width: 38rem; margin: 0.8rem 0 0; color: #3F566B; line-height: 1.5; }
.hero-steps {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 0.7rem;
    margin-top: 1.4rem;
}
.hero-step {
    padding: 0.9rem;
    border: 1px solid #CFE6F3;
    border-radius: 14px;
    background: #FFFFFF;
}
.hero-step span { display: block; margin-bottom: 0.45rem; color: #0B74A8; font-size: 0.72rem; font-weight: 850; letter-spacing: 0.08em; }
.hero-step strong { display: block; color: #0B2540; font-size: 0.9rem; }
.hero-step small { display: block; margin-top: 0.3rem; color: #4A6075; font-size: 0.78rem; line-height: 1.35; }
.env-pill {
    display: inline-block;
    margin: 0 0 0.8rem;
    padding: 0.4rem 0.8rem;
    border-radius: 999px;
    background: #DCEEFF;
    color: #0B4F8A;
    font-size: 0.78rem;
    font-weight: 750;
}
.login-title { margin: 0.2rem 0 0.2rem; color: #0B2540; font-size: 1.4rem; font-weight: 800; letter-spacing: -0.03em; }

@media (max-width: 900px) {
    .block-container { padding: 0.9rem 0.9rem 2rem; }
}
@media (max-width: 700px) {
    .hero-steps { grid-template-columns: 1fr; }
    .st-key-hero { padding: 1.1rem; border-radius: 18px; }
    .st-key-app-header { padding: 0.6rem 0.75rem; }
}
</style>
"""


def inject_css() -> None:
    st.markdown(APP_CSS, unsafe_allow_html=True)


@st.cache_resource(show_spinner=False)
def _logo_image() -> Image.Image:
    """The logo file has wide white margins; trim them so it fits a header."""
    image = Image.open(LOGO_PATH).convert("RGB")
    background = Image.new("RGB", image.size, (255, 255, 255))
    box = ImageChops.difference(image, background).point(
        lambda value: 255 if value > 24 else 0
    ).getbbox()
    if box is None:
        return image
    pad = 12
    left, top, right, bottom = box
    return image.crop(
        (
            max(left - pad, 0),
            max(top - pad, 0),
            min(right + pad, image.width),
            min(bottom + pad, image.height),
        )
    )


def render_logo(width: int) -> None:
    st.image(_logo_image(), width=width)


def status_chip(label: str, status: str | None) -> str:
    background, color = STATUS_CHIP_COLORS.get(status or "", DEFAULT_CHIP)
    return (
        f'<span class="status-chip" style="background:{background};color:{color}">'
        f"{escape(label)}</span>"
    )


def render_status_chip(label: str, status: str | None) -> None:
    st.markdown(status_chip(label, status), unsafe_allow_html=True)


def render_header(
    *,
    role: str | None = None,
    user_name: str | None = None,
    on_sign_out=None,
) -> None:
    """Top bar: logo, language switch and, when signed in, role and sign-out."""
    with st.container(border=True, key="app-header", horizontal=True, vertical_alignment="center"):
        render_logo(120)
        if role:
            st.markdown(
                f'<span class="header-title">{escape(t("topbar_" + role))}</span> '
                f'<span class="role-badge">{escape(t("role_" + role))}</span>',
                unsafe_allow_html=True,
            )
        render_language_switch()
        if user_name and on_sign_out:
            st.markdown(
                f'<span class="header-user">{escape(t("signed_in_as", name=user_name))}</span>',
                unsafe_allow_html=True,
            )
            if st.button(t("sign_out"), key="staff-sign-out"):
                on_sign_out()
