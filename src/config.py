"""Application configuration, environment loading, and Gemini LLM factory."""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv

# Base paths
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
ROLES_FILE = DATA_DIR / "roles.json"
SAMPLES_DIR = DATA_DIR / "samples"

# Load local .env file without overriding existing environment variables
load_dotenv(PROJECT_ROOT / ".env", override=False)

DEFAULT_MODEL = "gemini-3.5-flash-lite"
DEFAULT_TEMPERATURE = 0.2

SUPPORTED_MODELS = [
    "gemini-3.5-flash-lite",
    "gemini-3.6-flash",
    "gemini-3.6-pro",
]

# Default configurable weights for deterministic role-fit scoring (must sum to 100)
DEFAULT_SCORING_WEIGHTS = {
    "core_skills": 45.0,
    "secondary_skills": 20.0,
    "bonus_skills": 10.0,
    "projects": 15.0,
    "education_experience": 10.0,
}

# Standard skill categories used across parser, matcher, and UI
SKILL_CATEGORIES = [
    "Programming",
    "Databases",
    "Data Analysis",
    "Machine Learning",
    "Deep Learning",
    "NLP",
    "Generative AI",
    "Cloud & MLOps",
    "Development Tools",
    "Soft Skills",
]


@dataclass(frozen=True)
class AppSettings:
    """Resolved runtime configuration for CareerCompass AI."""

    api_key: Optional[str]
    model_name: str
    temperature: float
    has_api_key: bool


def _read_streamlit_secret(key: str) -> Optional[str]:
    """Safely read a key from Streamlit secrets without failing outside Streamlit."""
    try:
        import streamlit as st

        if key in st.secrets:
            val = str(st.secrets[key]).strip()
            return val if val else None
    except Exception:
        return None
    return None


def get_api_key() -> Optional[str]:
    """Retrieve Gemini API key from environment variables or Streamlit secrets.

    Checks GEMINI_API_KEY first, then GOOGLE_API_KEY. Never returns placeholder values.
    """
    candidates = [
        os.getenv("GEMINI_API_KEY"),
        os.getenv("GOOGLE_API_KEY"),
        _read_streamlit_secret("GEMINI_API_KEY"),
        _read_streamlit_secret("GOOGLE_API_KEY"),
    ]
    placeholders = {"your_gemini_api_key_here", "YOUR_API_KEY", "changeme", ""}
    for value in candidates:
        if value and value.strip() not in placeholders:
            return value.strip()
    return None


def get_settings(
    model_override: Optional[str] = None,
    temperature_override: Optional[float] = None,
) -> AppSettings:
    """Return resolved application settings."""
    api_key = get_api_key()
    env_model = os.getenv("GEMINI_MODEL") or _read_streamlit_secret("GEMINI_MODEL")
    model_name = (model_override or env_model or DEFAULT_MODEL).strip()

    env_temp = os.getenv("GEMINI_TEMPERATURE") or _read_streamlit_secret("GEMINI_TEMPERATURE")
    if temperature_override is not None:
        temperature = float(temperature_override)
    elif env_temp is not None:
        try:
            temperature = float(env_temp)
        except ValueError:
            temperature = DEFAULT_TEMPERATURE
    else:
        temperature = DEFAULT_TEMPERATURE

    temperature = max(0.0, min(1.0, temperature))
    return AppSettings(
        api_key=api_key,
        model_name=model_name,
        temperature=temperature,
        has_api_key=bool(api_key),
    )


@lru_cache(maxsize=8)
def _cached_llm(
    model_name: str,
    api_key: str,
    temperature: float,
    thinking_level: Optional[str],
    thinking_budget: Optional[int],
    retries: int,
    request_timeout: float,
):
    """Cache ChatGoogleGenerativeAI instances to reuse client connections across clicks."""
    from langchain_google_genai import ChatGoogleGenerativeAI

    kwargs = {
        "model": model_name,
        "google_api_key": api_key,
        "retries": retries,
        "request_timeout": request_timeout,
    }
    # Gemini 3.6 models use fixed sampling defaults and warn if temperature is passed
    if "3.6" not in model_name:
        kwargs["temperature"] = temperature
    if thinking_level is not None:
        kwargs["thinking_level"] = thinking_level
    elif thinking_budget is not None:
        kwargs["thinking_budget"] = thinking_budget

    return ChatGoogleGenerativeAI(**kwargs)


def get_llm(
    model_name: Optional[str] = None,
    temperature: Optional[float] = None,
    thinking_budget: Optional[int] = 0,
):
    """Instantiate or reuse a configured ChatGoogleGenerativeAI model.

    Uses thinking_level='minimal' for Gemini 3.x Flash/Lite models for ~10x
    faster structured outputs (1-2s vs ~15s).

    Raises:
        RuntimeError: If no valid Gemini API key is configured.
    """
    settings = get_settings(model_override=model_name, temperature_override=temperature)
    if not settings.api_key:
        raise RuntimeError(
            "Gemini API key not found. Please set GEMINI_API_KEY in your environment, "
            "a local .env file, or .streamlit/secrets.toml."
        )

    low_model = settings.model_name.lower()
    thinking_level: Optional[str] = None
    effective_budget: Optional[int] = thinking_budget

    if "pro" in low_model:
        thinking_level = None
        effective_budget = None
    elif "3." in low_model:
        thinking_level = "minimal"
        effective_budget = None

    return _cached_llm(
        model_name=settings.model_name,
        api_key=settings.api_key,
        temperature=round(settings.temperature, 2),
        thinking_level=thinking_level,
        thinking_budget=effective_budget,
        retries=2,
        request_timeout=45.0,
    )
