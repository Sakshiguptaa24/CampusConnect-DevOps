import base64
from functools import lru_cache
from html import escape
import inspect
import os
import streamlit as st

PALETTE = {
    "bg": "#090D16",
    "sidebar": "#0D1422",
    "card": "#111827",
    "card_hover": "#162033",
    "border": "#263247",
    "violet": "#8B5CF6",
    "cyan": "#06B6D4",
    "emerald": "#10B981",
    "amber": "#F59E0B",
    "rose": "#F43F5E",
    "text": "#F8FAFC",
    "muted": "#94A3B8",
}

DARK_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Plus+Jakarta+Sans:wght@600;700;800&display=swap');

:root {
    --cc-bg: #090D16;
    --cc-sidebar: #0D1422;
    --cc-card: #111827;
    --cc-border: #263247;
    --cc-violet: #8B5CF6;
    --cc-cyan: #06B6D4;
    --cc-emerald: #10B981;
    --cc-text: #F8FAFC;
    --cc-muted: #94A3B8;
}

html, body, [data-testid="stAppViewContainer"], .stApp {
    background-color: #090D16 !important;
    color: #F8FAFC !important;
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
}

[data-testid="stAppViewContainer"] {
    background:
        radial-gradient(circle at 12% 8%, rgba(139, 92, 246, 0.14), transparent 36%),
        radial-gradient(circle at 88% 12%, rgba(6, 182, 212, 0.11), transparent 34%),
        #090D16 !important;
}

[data-testid="stHeader"] {
    background: rgba(9, 13, 22, 0.72) !important;
    backdrop-filter: blur(12px);
    border-bottom: 1px solid rgba(38, 50, 71, 0.65);
}

[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0D1422 0%, #090D16 100%) !important;
    border-right: 1px solid #263247 !important;
}

[data-testid="stSidebar"] * {
    color: #F8FAFC;
}

h1, h2, h3, h4, h5 {
    font-family: 'Plus Jakarta Sans', 'Inter', sans-serif !important;
    color: #F8FAFC !important;
    letter-spacing: -0.02em;
}

p, li, label, span {
    color: #E2E8F0;
}

.block-container {
    padding-top: 1.5rem !important;
    padding-bottom: 3rem !important;
    max-width: 1380px;
}

/* Form, Inputs, Selectboxes, Textareas */
[data-testid="stForm"],
div[data-testid="stExpander"] {
    background: rgba(17, 24, 39, 0.84) !important;
    border: 1px solid #263247 !important;
    border-radius: 14px !important;
    backdrop-filter: blur(10px);
}

div[data-testid="stExpander"] summary,
div[data-testid="stExpander"] summary * {
    color: #F8FAFC !important;
}

input, textarea, select,
[data-baseweb="input"] > div,
[data-baseweb="textarea"] > div,
[data-baseweb="select"] > div {
    background-color: #0D1422 !important;
    color: #F8FAFC !important;
    border-color: #263247 !important;
    border-radius: 10px !important;
}

[data-baseweb="popover"] ul,
[data-baseweb="menu"] {
    background-color: #111827 !important;
    border: 1px solid #263247 !important;
}

[data-baseweb="menu"] li:hover {
    background-color: rgba(139, 92, 246, 0.22) !important;
}

/* Tabs */
.stTabs [data-baseweb="tab-list"] {
    background: #0D1422 !important;
    border: 1px solid #263247;
    border-radius: 12px;
    padding: 4px;
    gap: 6px;
}

.stTabs [data-baseweb="tab"] {
    background: transparent !important;
    color: #94A3B8 !important;
    border-radius: 9px !important;
    font-weight: 600 !important;
    padding: 8px 16px !important;
}

.stTabs [aria-selected="true"] {
    background: linear-gradient(135deg, rgba(139, 92, 246, 0.28), rgba(6, 182, 212, 0.20)) !important;
    color: #F8FAFC !important;
    border: 1px solid rgba(139, 92, 246, 0.55) !important;
}

/* Buttons */
.stButton > button,
.stDownloadButton > button,
[data-testid="stFormSubmitButton"] > button {
    border-radius: 10px !important;
    font-weight: 600 !important;
    transition: all 0.18s ease !important;
    border: 1px solid #263247 !important;
    background: #111827 !important;
    color: #F8FAFC !important;
}

.stButton > button:hover,
.stDownloadButton > button:hover,
[data-testid="stFormSubmitButton"] > button:hover {
    border-color: #8B5CF6 !important;
    background: #1A2337 !important;
    box-shadow: 0 0 18px rgba(139, 92, 246, 0.28);
    transform: translateY(-1px);
}

.stButton > button[kind="primary"],
[data-testid="stFormSubmitButton"] > button[kind="primary"] {
    background: linear-gradient(135deg, #8B5CF6 0%, #6D28D9 60%, #06B6D4 130%) !important;
    border: 1px solid rgba(139, 92, 246, 0.85) !important;
    color: #FFFFFF !important;
    box-shadow: 0 6px 20px rgba(139, 92, 246, 0.30);
}

.stButton > button[kind="primary"]:hover {
    box-shadow: 0 8px 26px rgba(6, 182, 212, 0.38);
}

/* Radio sidebar navigation styling */
[data-testid="stSidebar"] .stRadio > div {
    gap: 4px !important;
}

[data-testid="stSidebar"] .stRadio label {
    background: transparent;
    border: 1px solid transparent;
    border-radius: 10px;
    padding: 7px 10px !important;
    transition: all 0.15s ease;
    margin-bottom: 1px;
}

[data-testid="stSidebar"] .stRadio label:hover {
    background: rgba(139, 92, 246, 0.12);
    border-color: rgba(139, 92, 246, 0.35);
}

/* DataFrames & Tables */
[data-testid="stDataFrame"], .stTable {
    background: #111827 !important;
    border: 1px solid #263247 !important;
    border-radius: 12px !important;
}

/* Alerts & Chat */
[data-testid="stAlert"] {
    background: rgba(17, 24, 39, 0.90) !important;
    border: 1px solid #263247 !important;
    border-radius: 12px !important;
    color: #F8FAFC !important;
}

[data-testid="stChatMessage"] {
    background: #111827 !important;
    border: 1px solid #263247 !important;
    border-radius: 14px !important;
    padding: 0.9rem 1.1rem !important;
}

/* File Uploader */
[data-testid="stFileUploaderDropzone"] {
    background: #0D1422 !important;
    border: 1px dashed #3B4C6B !important;
    border-radius: 12px !important;
}

/* Custom SaaS Hero & Glass Cards */
.cc-hero {
    background:
        radial-gradient(circle at 85% 20%, rgba(6, 182, 212, 0.24), transparent 45%),
        radial-gradient(circle at 12% 15%, rgba(139, 92, 246, 0.34), transparent 50%),
        linear-gradient(135deg, #111827 0%, #0D1422 100%);
    border: 1px solid #263247;
    border-radius: 18px;
    padding: 1.85rem 2rem;
    margin-bottom: 1.35rem;
    box-shadow: 0 18px 40px rgba(0, 0, 0, 0.45), inset 0 1px 0 rgba(255, 255, 255, 0.06);
}

.cc-pill {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    background: rgba(139, 92, 246, 0.16);
    border: 1px solid rgba(139, 92, 246, 0.45);
    color: #DDD6FE !important;
    padding: 4px 12px;
    border-radius: 9999px;
    font-size: 0.76rem;
    font-weight: 700;
    letter-spacing: 0.02em;
}

.cc-pill-cyan {
    background: rgba(6, 182, 212, 0.14);
    border-color: rgba(6, 182, 212, 0.45);
    color: #A5F3FC !important;
}

.cc-pill-emerald {
    background: rgba(16, 185, 129, 0.14);
    border-color: rgba(16, 185, 129, 0.45);
    color: #A7F3D0 !important;
}

.cc-pill-amber {
    background: rgba(245, 158, 11, 0.14);
    border-color: rgba(245, 158, 11, 0.45);
    color: #FDE68A !important;
}

.cc-pill-rose {
    background: rgba(244, 63, 94, 0.14);
    border-color: rgba(244, 63, 94, 0.45);
    color: #FECDD3 !important;
}

.cc-card {
    background: linear-gradient(180deg, rgba(17, 24, 39, 0.96) 0%, rgba(13, 20, 34, 0.96) 100%);
    border: 1px solid #263247;
    border-radius: 16px;
    padding: 1.25rem;
    margin-bottom: 0.9rem;
    transition: border-color 0.2s ease, transform 0.2s ease, box-shadow 0.2s ease;
    box-shadow: 0 10px 24px rgba(0, 0, 0, 0.32);
}

.cc-card:hover {
    border-color: rgba(139, 92, 246, 0.65);
    box-shadow: 0 14px 32px rgba(139, 92, 246, 0.14);
}

.cc-event-card {
    background: #111827;
    border: 1px solid #263247;
    border-radius: 16px;
    overflow: hidden;
    margin-bottom: 0.6rem;
    transition: transform 0.22s ease, border-color 0.22s ease, box-shadow 0.22s ease;
    box-shadow: 0 12px 28px rgba(0, 0, 0, 0.4);
}

.cc-event-card:hover {
    transform: translateY(-3px);
    border-color: #8B5CF6;
    box-shadow: 0 16px 36px rgba(139, 92, 246, 0.20);
}

.cc-event-img-wrap {
    position: relative;
    width: 100%;
    aspect-ratio: 16 / 9;
    overflow: hidden;
    background: #090D16;
}

.cc-event-img-wrap img {
    width: 100%;
    height: 100%;
    object-fit: cover;
    display: block;
    transition: transform 0.35s ease;
}

.cc-event-card:hover .cc-event-img-wrap img {
    transform: scale(1.04);
}

.cc-event-overlay {
    position: absolute;
    inset: 0;
    background: linear-gradient(180deg, rgba(9, 13, 22, 0.10) 0%, rgba(9, 13, 22, 0.88) 100%);
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    padding: 0.85rem;
}

.cc-event-body {
    padding: 1.05rem 1.15rem 1.15rem 1.15rem;
}

.cc-kpi {
    background: linear-gradient(145deg, #111827 0%, #0D1422 100%);
    border: 1px solid #263247;
    border-radius: 15px;
    padding: 1.15rem 1.2rem;
    box-shadow: 0 8px 22px rgba(0, 0, 0, 0.28);
}

.cc-kpi-val {
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 1.85rem;
    font-weight: 800;
    background: linear-gradient(90deg, #F8FAFC 20%, #A78BFA 70%, #22D3EE 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    line-height: 1.15;
}

.cc-kpi-lbl {
    font-size: 0.78rem;
    font-weight: 600;
    color: #94A3B8 !important;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    margin-top: 0.35rem;
}

.cc-progress-track {
    width: 100%;
    height: 7px;
    background: #1E293B;
    border-radius: 9999px;
    overflow: hidden;
    margin: 0.55rem 0;
}

.cc-progress-fill {
    height: 100%;
    border-radius: 9999px;
    background: linear-gradient(90deg, #8B5CF6, #06B6D4);
}

.cc-ticket {
    background: linear-gradient(135deg, #111827 0%, #151E32 100%);
    border: 1px dashed #475569;
    border-radius: 16px;
    padding: 1.25rem;
    margin-bottom: 0.85rem;
}

.cc-muted {
    color: #94A3B8 !important;
    font-size: 0.86rem;
}

@media (max-width: 768px) {
    .cc-hero { padding: 1.25rem 1.1rem; }
    .cc-kpi-val { font-size: 1.45rem; }
}
</style>
"""


def inject_dark_theme() -> None:
    st.markdown(DARK_CSS, unsafe_allow_html=True)


def esc(val) -> str:
    return escape(str(val or "")).replace("$", "&#36;")


def render_html(raw_html: str) -> None:
    """Render HTML cleanly without leading 4-space indentation or blank lines that trigger Markdown code blocks."""
    cleaned = "\n".join(line.strip() for line in raw_html.splitlines() if line.strip())
    if cleaned:
        st.markdown(cleaned, unsafe_allow_html=True)


def badge_html(text: str, tone: str = "violet") -> str:
    cls = {
        "violet": "cc-pill",
        "cyan": "cc-pill cc-pill-cyan",
        "emerald": "cc-pill cc-pill-emerald",
        "amber": "cc-pill cc-pill-amber",
        "rose": "cc-pill cc-pill-rose",
    }.get(tone, "cc-pill")
    return f'<span class="{cls}">{esc(text)}</span>'


def render_kpi_card(label: str, value, subtext: str = "") -> None:
    sub_html = f'<div class="cc-muted" style="margin-top:0.25rem;">{esc(subtext)}</div>' if subtext else ""
    render_html(
        f"""
        <div class="cc-kpi">
            <div class="cc-kpi-val">{esc(value)}</div>
            <div class="cc-kpi-lbl">{esc(label)}</div>
            {sub_html}
        </div>
        """
    )


def style_plotly_dark(fig):
    fig.update_layout(
        paper_bgcolor="rgba(17, 24, 39, 0.0)",
        plot_bgcolor="rgba(13, 20, 34, 0.55)",
        font=dict(color="#E2E8F0", family="Inter, sans-serif", size=12),
        title_font=dict(color="#F8FAFC", size=15),
        legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(color="#CBD5E1")),
        margin=dict(l=18, r=18, t=28, b=18),
        xaxis=dict(gridcolor="#1E293B", zerolinecolor="#263247"),
        yaxis=dict(gridcolor="#1E293B", zerolinecolor="#263247"),
    )
    return fig


@lru_cache(maxsize=16)
def image_to_data_uri(file_path: str) -> str:
    if not file_path or not os.path.exists(file_path):
        return ""
    ext = os.path.splitext(file_path)[1].lower().lstrip(".") or "webp"
    mime = "webp" if ext == "webp" else ("jpeg" if ext in ("jpg", "jpeg") else "png")
    with open(file_path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("ascii")
    return f"data:image/{mime};base64,{b64}"


def render_responsive_image(image_source, caption: str | None = None) -> None:
    """Render an image cleanly across both Streamlit 1.38 (use_column_width) and 1.40+ (use_container_width)."""
    params = inspect.signature(st.image).parameters
    if "use_container_width" in params:
        st.image(image_source, caption=caption, use_container_width=True)
    else:
        st.image(image_source, caption=caption, use_column_width=True)
