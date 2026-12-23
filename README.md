# CareerCompass AI 🚀
### Your Personal AI-Powered Career Development Assistant

[![Live Demo](https://img.shields.io/badge/Live-Demo-brightgreen)](https://careercompassai-fuhevtllvkrxgfucvkruxn.streamlit.app/)
[![Python](https://img.shields.io/badge/Python-3.x-blue)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-Frontend-FF4B4B)](https://streamlit.io/)
[![LangChain](https://img.shields.io/badge/LangChain-LLM%20Framework-green)](https://www.langchain.com/)
[![Gemini](https://img.shields.io/badge/Google-Gemini-orange)](https://ai.google.dev/)

**CareerCompass AI** is an AI-powered career development platform designed to help students, fresh graduates, and job seekers make informed career decisions. It analyses resumes, identifies existing skills, recommends suitable technology career paths, generates personalised learning roadmaps, evaluates job description compatibility, and conducts interactive mock interviews.

Instead of using separate tools for resume analysis, career guidance, skill development, and interview preparation, CareerCompass AI brings these activities together into one personalised application.

🔗 **Live Application:** [CareerCompass AI](https://careercompassai-fuhevtllvkrxgfucvkruxn.streamlit.app/)

---

## 🎯 What Does CareerCompass AI Do?

CareerCompass AI takes a user's resume as the starting point and helps them understand where they currently stand and what they can do to move towards their desired career.

The application follows a connected career development workflow:

1. **Understand your profile:** Upload a resume and extract your education, technical skills, projects, internships, and experience.
2. **Explore career opportunities:** Discover suitable entry-level technology roles based on your existing profile.
3. **Identify skill gaps:** Understand which competencies you already possess and which ones need improvement.
4. **Build a learning plan:** Receive a personalised roadmap for your selected career path.
5. **Evaluate job compatibility:** Compare your resume against actual job descriptions and identify missing requirements.
6. **Prepare for interviews:** Practise role-specific technical and project-based interviews and receive personalised feedback.

The goal is to turn resume analysis into an actionable career development experience.

---

## ✨ Key Features

### 1. AI Resume Parser & Skill Analyzer

Upload a resume in PDF or DOCX format and automatically extract:

- Personal and contact information
- Educational qualifications
- Technical and soft skills
- Internship and work experience
- Projects and technologies used
- Certifications

Skills are organised into relevant categories such as Programming, Databases, Data Analysis, Machine Learning, Deep Learning, NLP, Generative AI, Cloud & MLOps, and Development Tools.

The application distinguishes explicitly mentioned skills from inferred skills, provides supporting resume evidence, and allows users to review and edit the extracted profile.

### 2. AI Career Role Recommendations

Discover suitable entry-level technology career paths based on your skills, education, projects, and experience.

The application currently supports six roles:

- AI Engineer
- Machine Learning Engineer
- Data Scientist
- Data Analyst
- Python Developer
- Data Engineer

Each recommendation includes:

- Role description and responsibilities
- Matching skills
- Missing or insufficiently evidenced skills
- Role compatibility score
- Reasons supporting the recommendation

Role-fit scores are calculated through transparent, configurable Python-based competency matching rather than arbitrary LLM-generated percentages.

### 3. Personalised Learning Roadmap

Select a target career role and receive a personalised learning roadmap based on your existing skills and identified gaps.

Each roadmap includes:

- Learning phases and topic sequences
- Skills that need improvement
- Practical exercises and mini-projects
- Recommended learning resources
- Milestones and estimated durations
- Interactive progress tracking
- CSV export

The roadmap focuses on developing missing competencies instead of unnecessarily repeating topics the user has already covered.

### 4. Job Description Analyzer & Resume Matcher

Upload or paste a job description to evaluate how closely your resume aligns with the role requirements.

The application identifies:

- Matched skills
- Missing skills
- Partially matched requirements
- Supporting evidence from the resume
- Job description compatibility score

It can also suggest improvements to your professional summary and project or experience descriptions while preserving the information actually present in your profile.

### 5. AI Mock Interview Coach

Practise interviews tailored to your selected job role and resume.

Choose your interview category, difficulty level, and number of questions.

The interview coach:

- Generates role-specific questions.
- Conducts interviews one question at a time.
- Uses the candidate's resume and project experience to personalise questions.
- Evaluates answers based on technical correctness, conceptual understanding, completeness, and clarity.
- Provides constructive feedback and improved sample answers.
- Asks relevant follow-up questions.
- Generates a final interview performance report with strengths and areas for improvement.

### 6. Personal Career Dashboard

Access your career information from one central dashboard.

It includes:

- Career profile and skill overview
- Skill category distribution
- Job role compatibility comparisons
- Learning roadmap progress
- Recent job description analyses
- Mock interview performance summaries
- Downloadable career reports in Markdown, JSON, and CSV formats

---

## 🛠️ Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core programming and application logic |
| Streamlit | Interactive web application |
| LangChain | LLM application development and chain orchestration |
| Google Gemini API | Language model and AI-powered analysis |
| LangChain Document Loaders | PDF and DOCX document processing |
| Text Splitters | Handling lengthy documents in manageable chunks |
| ChatPromptTemplate | Structured prompt engineering |
| LCEL / Runnables | Composing reusable LLM chains |
| Pydantic | Structured outputs and data validation |
| Pandas | Data processing and report generation |

---

## 🏗️ Architecture

CareerCompass AI uses a modular, standalone LangChain architecture.

The application processes user-provided documents, extracts structured information through LLM chains, and uses Python-based logic for deterministic matching and calculations.

**High-level workflow:**

```text
              User
               |
               v
       Streamlit Interface
               |
               v
       Document Processing
       (PDF / DOCX Loaders)
               |
               v
          Text Splitters
               |
               v
      LangChain Prompt Chains
               |
               v
         Google Gemini
               |
               v
      Pydantic Structured Output
               |
               v
       Python Business Logic
               |
       +-------+--------+
       |       |        |
       v       v        v
    Career   Job JD   Interview
    Matching Analysis Evaluation
       |       |        |
       +-------+--------+
               |
               v
       Personalised Results
               |
               v
         Streamlit Dashboard
```

### LangChain Concepts Demonstrated

This project demonstrates practical implementation of:

- Chat Models
- Message Handling
- Prompt Templates
- Document Loaders
- Text Splitters
- Pydantic Structured Outputs
- LCEL and Runnable Composition
- Conversation History using `MessagesPlaceholder`
- Modular and reusable LLM chains

**Architecture Note:** CareerCompass AI is intentionally built as a standalone LangChain application. It does not use RAG, embeddings, vector databases, retrievers, autonomous agents, or agentic workflows.

---

## 📁 Project Structure

```text
Career_Compass_AI/
│
├── app.py
├── requirements.txt
├── .env.example
├── README.md
│
├── data/
│   ├── roles.json
│   └── samples/
│       ├── sample_resume.pdf
│       ├── sample_resume.docx
│       └── sample_jd.txt
│
├── scripts/
│   └── generate_samples.py
│
├── src/
│   ├── config.py
│   ├── schemas.py
│   ├── document_loader.py
│   ├── role_matcher.py
│   ├── prompts.py
│   ├── chains.py
│   ├── interview.py
│   ├── reports.py
│   │
│   └── ui/
│       └── Streamlit pages and styling
│
└── tests/
    └── Unit tests
```

---

## ⚙️ Setup & Installation

Follow these steps to run CareerCompass AI locally.

### Prerequisites

- Python installed on your system
- Git
- A Google Gemini API key

### 1. Clone the repository

```bash
git clone https://github.com/vicky1332/Career_Compass_AI.git
cd Career_Compass_AI
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

Activate it:

**Windows (PowerShell):**
```powershell
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux:**
```bash
source .venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configure the Gemini API key

Obtain a Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey).

Create a `.env` file by copying the provided template.

**Windows (PowerShell):**
```powershell
Copy-Item .env.example .env
```

**macOS / Linux:**
```bash
cp .env.example .env
```

Open `.env` and configure:

```env
GEMINI_API_KEY=your_actual_gemini_api_key
GEMINI_MODEL=gemini-3.5-flash-lite
GEMINI_TEMPERATURE=0.2
```

The model setting is optional and can be changed to another supported Gemini model.

**Important:** Never commit your `.env` file or expose your API key publicly.

Alternatively, configure Streamlit secrets by creating `.streamlit/secrets.toml`:

```toml
GEMINI_API_KEY = "your_actual_gemini_api_key"
GEMINI_MODEL = "gemini-3.5-flash-lite"
GEMINI_TEMPERATURE = "0.2"
```

The application can also read `GOOGLE_API_KEY` as an alternative API-key environment variable.

### 5. Run the application

```bash
streamlit run app.py
```

The application will open in your browser at:

```text
http://localhost:8501
```

---

## 🧪 Quick Demo with Sample Data

The repository includes synthetic sample documents to help you explore the application without uploading your own resume.

Available samples:

- `data/samples/sample_resume.pdf`
- `data/samples/sample_resume.docx`
- `data/samples/sample_jd.txt`

You can load the sample resume directly from:

**Resume Analysis → Load & Parse Sample**

You can load the sample job description from:

**Job Description Matching → Load Sample JD**

These files contain synthetic demonstration data and are intended for testing the application.

---

## ✅ Running Tests

Execute the unit tests using:

```bash
pytest -v
```

The test suite covers:

- Pydantic schema validation
- Chunk-level resume profile merging and deduplication
- Skill alias normalisation
- Deterministic role-fit scoring
- Custom scoring weight normalisation
- Job description compatibility scoring
- Interview session history tracking
- Pandas and Markdown report generation

---

## 🔒 Privacy & Scope

- Uploaded resumes and personal information are processed in temporary directories and retained within the active Streamlit session.
- Use **Reset Session Data** in the sidebar to clear the application's session data.
- Resume content is sent to the configured Google Gemini API for AI-powered analysis. Avoid uploading confidential personal information unless you are comfortable with this processing.
- The initial version supports text-based PDF and DOCX resumes. Scanned or image-only PDF processing through OCR is not supported.
- Role-fit and job compatibility scores are guidance-based competency alignment measures, not guarantees of employment or hiring probabilities.
- AI-generated recommendations and interview evaluations should be reviewed by the user.

---

## 👨‍💻 Author
Trivikram Kambhampati
