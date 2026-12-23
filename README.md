# CareerCompass AI

**CareerCompass AI** is a personalised AI career development platform built with **Python**, **Streamlit**, **LangChain**, and the **Google Gemini API**. It helps students, fresh graduates, and job seekers understand their skills, discover suitable entry-level technology roles, close skill gaps with tailored learning roadmaps, align their resumes with job descriptions, and practise role-specific mock interviews.

> **Architecture Note:** This is a **standalone LangChain** application — **not** a RAG or agentic system. It intentionally uses document loaders, text splitters, `ChatPromptTemplate`, LCEL runnables, Pydantic structured outputs, and explicit `MessagesPlaceholder` conversation history without vector databases, embeddings, retrievers, or autonomous agents.

## Features

1. **AI Resume Parser** — Upload text-based PDF or DOCX resumes. Uses LangChain document loaders (`PyPDFLoader`, `Docx2txtLoader`) and `RecursiveCharacterTextSplitter` to extract and merge a deduplicated structured profile. Distinguishes **explicit** vs **inferred** skills, categorises skills into clear groups, and lets users review and edit the profile.
2. **Career Role Recommendations** — Evaluates the candidate profile against six structured entry-level technology role competency profiles in `data/roles.json` (`AI Engineer`, `Machine Learning Engineer`, `Data Scientist`, `Data Analyst`, `Python Developer`, `Data Engineer`). Uses **deterministic Python scoring** with configurable weights (not LLM-invented percentages or hiring probabilities), paired with grounded Gemini explanations.
3. **Personalised Learning Roadmap** — Generates a phased, gap-focused roadmap for any selected target role, skipping deep modules for skills already covered. Includes topics, practical exercises, mini-projects, milestones, resources, interactive progress checkboxes, and CSV export.
4. **Job Description Analyser** — Paste or upload a JD (PDF, DOCX, TXT) to compute a deterministic compatibility index (75% required / 25% preferred skills), matched/missing/partial requirements, supporting resume evidence, and optional **truthful** professional summary and bullet rewrites.
5. **AI Mock Interview Coach** — Conducts one-question-at-a-time text mock interviews tailored to the selected role and candidate resume. Evaluates technical correctness, conceptual understanding, completeness, and clarity using modern `MessagesPlaceholder` context (no deprecated memory APIs), provides stronger answers and follow-ups, and generates a final performance report.
6. **Career Dashboard** — Central hub displaying KPIs, skill category distribution chart, role-fit comparison chart, roadmap progress, recent JD analyses, interview summaries, and downloadable Markdown/JSON/CSV reports.

## Project Structure

```text
Career_Compass_AI/
├── app.py                        # Streamlit entry point & navigation
├── requirements.txt              # Project dependencies
├── .env.example                  # Placeholder API key template
├── README.md
├── data/
│   ├── roles.json                # Structured competency profiles (6 roles)
│   └── samples/                  # Synthetic sample resume (PDF/DOCX/TXT) & JD
├── scripts/
│   └── generate_samples.py       # Reproducible generator for sample PDF/DOCX
├── src/
│   ├── config.py                 # Env/secrets config & Gemini LLM factory
│   ├── schemas.py                # Pydantic v2 structured output schemas
│   ├── document_loader.py        # LangChain PDF/DOCX loaders & text splitters
│   ├── role_matcher.py           # Deterministic merging, matching & scoring
│   ├── prompts.py                # Reusable ChatPromptTemplate definitions
│   ├── chains.py                 # Modular LCEL chains
│   ├── interview.py              # Session interview manager (MessagesPlaceholder)
│   ├── reports.py                # Pandas tables & downloadable report builders
│   └── ui/                       # Modular Streamlit pages & CSS styling
└── tests/                        # Unit tests for schemas, matcher & reports
```

## Setup & Installation

### 1. Clone or open the project directory

```bash
cd Career_Compass_AI
```

### 2. Create a virtual environment (recommended)

```bash
python -m venv venv
# Windows (PowerShell):
.\venv\Scripts\Activate.ps1
# macOS / Linux:
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure your Gemini API key

Copy `.env.example` to `.env` and add your Google Gemini API key (obtain one from Google AI Studio):

```bash
cp .env.example .env
```

Edit `.env`:

```env
GEMINI_API_KEY=your_actual_gemini_api_key
GEMINI_MODEL=gemini-2.5-flash
GEMINI_TEMPERATURE=0.2
```

Alternatively, you can configure `.streamlit/secrets.toml`:

```toml
GEMINI_API_KEY = "your_actual_gemini_api_key"
```

Never commit `.env` or `secrets.toml` to version control.

## Running the Application

```bash
streamlit run app.py
```

The app will open in your browser at `http://localhost:8501`.

### Quick Demo with Synthetic Data

Synthetic sample files are included in `data/samples/`:
- `sample_resume.pdf` / `sample_resume.docx` (can be loaded directly from **Resume Analysis → Load & Parse Sample**)
- `sample_jd.txt` (can be loaded directly from **Job Description Matching → Load Sample JD**)

## Running Tests

```bash
pytest -v
```

The unit test suite validates Pydantic schemas, chunk-level profile merging/deduplication, alias normalization, deterministic role-fit scoring, custom weight normalization, JD compatibility scoring, interview session history tracking, and Pandas/Markdown report generation.

## Privacy & Scope Notes

- Uploaded resumes and personal details are processed in **ephemeral temporary directories** and kept only in your active Streamlit session. Use **Reset Session Data** in the sidebar to clear everything immediately.
- Currently supports text-based PDF and DOCX resumes. OCR for scanned/image-only PDFs is outside the initial scope.
- Role-fit and JD compatibility scores are transparent competency-alignment indices computed in Python — not hiring probabilities.
