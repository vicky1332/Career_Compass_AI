"""Custom CSS styling for a crisp, cohesive light-mode SaaS Streamlit experience."""

from __future__ import annotations

import streamlit as st

CUSTOM_CSS = """
<style>
    /* Global canvas & typography */
    .stApp {
        background: #F8FAFC;
        color: #0F172A;
    }

    /* Style top header bar cleanly to match light canvas */
    header[data-testid="stHeader"] {
        background: rgba(248, 250, 252, 0.92);
        backdrop-filter: blur(8px);
        border-bottom: 1px solid #E2E8F0;
    }

    /* Tighten main container padding cleanly */
    .block-container {
        padding-top: 2.2rem;
        padding-bottom: 3rem;
        max-width: 1200px;
    }

    /* Sidebar polish */
    section[data-testid="stSidebar"] {
        background: #FFFFFF;
        border-right: 1px solid #E2E8F0;
    }
    section[data-testid="stSidebar"] * {
        color: #0F172A;
    }
    section[data-testid="stSidebar"] .stCaption,
    section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p {
        color: #475569 !important;
        font-size: 0.82rem;
        line-height: 1.45;
    }

    /* Sidebar nav radio styled as clean pills */
    section[data-testid="stSidebar"] div[role="radiogroup"] {
        gap: 0.28rem;
    }
    section[data-testid="stSidebar"] div[role="radiogroup"] > label {
        background: transparent;
        border-radius: 10px;
        padding: 0.45rem 0.7rem;
        border: 1px solid transparent;
        transition: background 0.15s ease, border-color 0.15s ease;
    }
    section[data-testid="stSidebar"] div[role="radiogroup"] > label:hover {
        background: #F1F5F9;
    }
    section[data-testid="stSidebar"] div[role="radiogroup"] > label:has(input:checked) {
        background: #EEF2FF;
        border-color: #C7D2FE;
    }
    section[data-testid="stSidebar"] div[role="radiogroup"] > label p {
        font-size: 0.92rem;
        font-weight: 500;
        color: #334155 !important;
        margin: 0;
    }
    section[data-testid="stSidebar"] div[role="radiogroup"] > label:has(input:checked) p {
        color: #3730A3 !important;
        font-weight: 700;
    }

    /* Brand header in sidebar */
    .cc-brand {
        padding: 0.25rem 0 0.85rem 0;
        border-bottom: 1px solid #E2E8F0;
        margin-bottom: 0.9rem;
        display: flex;
        align-items: center;
        gap: 0.65rem;
    }
    .cc-brand-icon {
        width: 36px;
        height: 36px;
        border-radius: 10px;
        background: linear-gradient(135deg, #4F46E5 0%, #6366F1 100%);
        color: #FFFFFF !important;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 1.05rem;
        font-weight: 700;
        flex-shrink: 0;
        box-shadow: 0 2px 8px rgba(79, 70, 229, 0.28);
    }
    .cc-brand-title {
        font-size: 1.12rem;
        font-weight: 800;
        color: #0F172A !important;
        letter-spacing: -0.02em;
        margin: 0;
        line-height: 1.2;
    }
    .cc-brand-sub {
        font-size: 0.74rem;
        color: #64748B !important;
        margin: 0.1rem 0 0 0;
    }

    /* Selectbox & inputs light polish */
    section[data-testid="stSidebar"] [data-baseweb="select"] > div {
        background-color: #F8FAFC !important;
        border-color: #CBD5E1 !important;
        color: #0F172A !important;
        border-radius: 8px;
    }

    /* Page hero header */
    .cc-page-header {
        background: linear-gradient(135deg, #FFFFFF 0%, #EEF2FF 100%);
        border: 1px solid #E2E8F0;
        border-radius: 16px;
        padding: 1.35rem 1.6rem;
        margin-bottom: 1.25rem;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
    }
    .cc-page-title {
        font-size: 1.65rem;
        font-weight: 800;
        color: #0F172A;
        margin: 0;
        letter-spacing: -0.025em;
    }
    .cc-page-subtitle {
        font-size: 0.94rem;
        color: #475569;
        margin: 0.3rem 0 0 0;
        line-height: 1.45;
    }

    /* Hero Welcome Banner */
    .cc-hero {
        background: linear-gradient(135deg, #1E1B4B 0%, #3730A3 55%, #4F46E5 100%);
        border-radius: 18px;
        padding: 2rem 2.2rem;
        color: #FFFFFF;
        margin-bottom: 1.35rem;
        box-shadow: 0 10px 25px -10px rgba(79, 70, 229, 0.4);
    }
    .cc-hero-eyebrow {
        display: inline-block;
        background: rgba(255, 255, 255, 0.16);
        color: #E0E7FF;
        padding: 0.25rem 0.7rem;
        border-radius: 999px;
        font-size: 0.75rem;
        font-weight: 600;
        letter-spacing: 0.04em;
        text-transform: uppercase;
        margin-bottom: 0.75rem;
    }
    .cc-hero h2 {
        color: #FFFFFF !important;
        font-size: 1.75rem;
        font-weight: 800;
        margin: 0 0 0.5rem 0;
        letter-spacing: -0.02em;
    }
    .cc-hero p {
        color: #E0E7FF !important;
        font-size: 0.98rem;
        margin: 0;
        max-width: 680px;
        line-height: 1.55;
    }

    /* Feature step cards on welcome dashboard */
    .cc-feature-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 14px;
        padding: 1.15rem 1.25rem;
        height: 100%;
        box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03);
        margin-bottom: 0.75rem;
    }
    .cc-feature-step {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: 26px;
        height: 26px;
        border-radius: 8px;
        background: #EEF2FF;
        color: #4F46E5;
        font-size: 0.8rem;
        font-weight: 700;
        margin-bottom: 0.6rem;
    }
    .cc-feature-title {
        font-size: 0.98rem;
        font-weight: 700;
        color: #0F172A;
        margin: 0 0 0.28rem 0;
    }
    .cc-feature-desc {
        font-size: 0.84rem;
        color: #475569;
        margin: 0;
        line-height: 1.45;
    }

    /* Metric / KPI card */
    .cc-kpi-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 14px;
        padding: 1rem 1.15rem;
        height: 100%;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
    }
    .cc-kpi-label {
        font-size: 0.75rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: #64748B;
        margin-bottom: 0.35rem;
    }
    .cc-kpi-value {
        font-size: 1.6rem;
        font-weight: 800;
        color: #0F172A;
        line-height: 1.2;
    }
    .cc-kpi-note {
        font-size: 0.8rem;
        color: #64748B;
        margin-top: 0.3rem;
    }

    /* Pill badges */
    .cc-badge-row {
        display: flex;
        flex-wrap: wrap;
        gap: 0.4rem;
        margin: 0.35rem 0 0.55rem 0;
    }
    .cc-badge {
        display: inline-block;
        padding: 0.22rem 0.65rem;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 600;
        line-height: 1.3;
    }
    .cc-badge-indigo {
        background: #EEF2FF;
        color: #3730A3;
        border: 1px solid #C7D2FE;
    }
    .cc-badge-green {
        background: #ECFDF5;
        color: #065F46;
        border: 1px solid #A7F3D0;
    }
    .cc-badge-amber {
        background: #FFFBEB;
        color: #92400E;
        border: 1px solid #FDE68A;
    }
    .cc-badge-rose {
        background: #FEF2F2;
        color: #991B1B;
        border: 1px solid #FECACA;
    }
    .cc-badge-slate {
        background: #F1F5F9;
        color: #334155;
        border: 1px solid #CBD5E1;
    }

    /* Status dot */
    .cc-status-pill {
        display: inline-flex;
        align-items: center;
        gap: 0.4rem;
        padding: 0.3rem 0.7rem;
        border-radius: 999px;
        font-size: 0.76rem;
        font-weight: 600;
        margin-bottom: 0.6rem;
        width: 100%;
        justify-content: center;
    }
    .cc-status-ok {
        background: #ECFDF5;
        color: #065F46 !important;
        border: 1px solid #A7F3D0;
    }
    .cc-status-warn {
        background: #FFFBEB;
        color: #92400E !important;
        border: 1px solid #FDE68A;
    }

    /* Subtle callout */
    .cc-disclaimer {
        font-size: 0.82rem;
        color: #334155;
        background: #EEF2FF;
        border-left: 3px solid #4F46E5;
        padding: 0.6rem 0.9rem;
        border-radius: 0 10px 10px 0;
        margin: 0.5rem 0 0.9rem 0;
    }

    /* Buttons */
    .stButton > button, .stDownloadButton > button {
        border-radius: 10px;
        font-weight: 600;
        padding: 0.48rem 1rem;
        transition: all 0.15s ease;
    }
    .stButton > button[kind="primary"] {
        background: linear-gradient(135deg, #4F46E5 0%, #4338CA 100%);
        border: none;
        color: #FFFFFF;
        box-shadow: 0 2px 6px rgba(79, 70, 229, 0.28);
    }
    .stButton > button[kind="primary"]:hover {
        background: linear-gradient(135deg, #4338CA 0%, #3730A3 100%);
        box-shadow: 0 4px 12px rgba(79, 70, 229, 0.35);
    }
    .stButton > button[kind="primary"]:disabled,
    .stButton > button:disabled {
        background: #E2E8F0 !important;
        color: #94A3B8 !important;
        box-shadow: none !important;
        cursor: not-allowed !important;
        border: 1px solid #CBD5E1 !important;
    }

    /* Empty state box */
    .cc-empty {
        background: #FFFFFF;
        border: 1px dashed #CBD5E1;
        border-radius: 14px;
        padding: 1.8rem 1.5rem;
        text-align: center;
        color: #475569;
        margin: 0.8rem 0;
    }
    .cc-empty h4 {
        color: #0F172A;
        margin: 0 0 0.35rem 0;
    }

    /* Clean bordered containers */
    [data-testid="stVerticalBlockBorderWrapper"] {
        background: #FFFFFF;
        border-radius: 14px !important;
        border-color: #E2E8F0 !important;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.03);
    }
</style>
"""


def inject_styles() -> None:
    """Inject global CSS styles into the active Streamlit page."""
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)
