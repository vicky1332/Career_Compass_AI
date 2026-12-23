"""Reusable Streamlit UI components for CareerCompass AI."""

from __future__ import annotations

import html
from typing import Iterable, Optional

import streamlit as st


def render_page_header(title: str, subtitle: str) -> None:
    st.markdown(
        f"""
        <div class="cc-page-header">
            <div class="cc-page-title">{html.escape(title)}</div>
            <div class="cc-page-subtitle">{html.escape(subtitle)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_card(label: str, value: str, note: str = "") -> None:
    note_html = f'<div class="cc-kpi-note">{html.escape(note)}</div>' if note else ""
    st.markdown(
        f"""
        <div class="cc-kpi-card">
            <div class="cc-kpi-label">{html.escape(label)}</div>
            <div class="cc-kpi-value">{html.escape(value)}</div>
            {note_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_badges(items: Iterable[str], tone: str = "indigo", empty_text: str = "None") -> None:
    """Render wrapped pill badges. Tone: indigo | green | amber | rose | slate."""
    clean = [str(i).strip() for i in items if str(i).strip()]
    if not clean:
        st.caption(empty_text)
        return
    cls = f"cc-badge cc-badge-{tone}"
    chips = "".join(f'<span class="{cls}">{html.escape(item)}</span>' for item in clean)
    st.markdown(f'<div class="cc-badge-row">{chips}</div>', unsafe_allow_html=True)


def render_disclaimer(text: str) -> None:
    st.markdown(f'<div class="cc-disclaimer">{html.escape(text)}</div>', unsafe_allow_html=True)


def render_empty_state(title: str, body: str, button_label: Optional[str] = None, target_page: Optional[str] = None) -> None:
    st.markdown(
        f"""
        <div class="cc-empty">
            <h4>{html.escape(title)}</h4>
            <p style="margin:0;font-size:0.9rem;">{html.escape(body)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if button_label and target_page:
        col1, col2, col3 = st.columns([2, 1.5, 2])
        with col2:
            if st.button(button_label, type="primary", use_container_width=True):
                st.session_state["nav_target"] = target_page
                st.rerun()


def score_tone(score: float) -> str:
    if score >= 75:
        return "green"
    if score >= 55:
        return "indigo"
    if score >= 40:
        return "amber"
    return "rose"
