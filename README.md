# 🤖 AI Resume Screening Tool

An intelligent, multi-agent resume screening system powered by **LangChain** and **Google Gemini**. It automatically evaluates a candidate's resume against a job description across three dimensions — skills, experience, and salary alignment — and delivers a structured hiring decision.

---

## 📋 Table of Contents

- [Overview](#overview)
- [How It Works](#how-it-works)
- [Project Structure](#project-structure)
- [Tech Stack](#tech-stack)
- [Setup & Installation](#setup--installation)
- [Running the App](#running-the-app)
- [Agent Architecture](#agent-architecture)
- [Example Output](#example-output)
- [Configuration](#configuration)
- [Known Limitations](#known-limitations)

---

## Overview

Most resume screening is manual, slow, and inconsistent. This tool automates that process using a **supervisor-agent pattern**: a top-level "Recruiting Manager" agent delegates to three specialist sub-agents, then synthesizes their findings into a final APPROVE / REJECT decision with a score out of 100.

**What it evaluates:**

| Signal | Agent | Data Source |
|---|---|---|
| Skills & education match | `sked_agent` | Wikipedia |
| Work experience & seniority fit | `wexp_agent` | DuckDuckGo web search |
| Market salary alignment | `salary_agent` | DuckDuckGo web search |

---

## How It Works

```
User uploads Resume + Job Description
            │
            ▼
    Supervisor Agent (sup_agent)
    "Senior Recruiting Manager"
            │
     ┌──────┼──────┐
     ▼      ▼      ▼
  Skills  Experience  Salary
  Agent    Agent      Agent
     │      │          │
     └──────┴──────────┘
                │
                ▼
     Final Decision: APPROVE / REJECT
     Score: 0–100  |  Summary
```

1. You upload or paste a resume and job description into the Streamlit UI.
2. The supervisor agent receives both and calls all three specialist tools (in parallel where possible).
3. Each specialist agent researches its domain (via Wikipedia or web search) and returns a structured result.
4. The supervisor reads all three outputs and produces a final, structured hiring decision.

---

## Project Structure

```
ResumeScreening/
│
├── Agents.py           # All agent definitions and tool wrappers
├── app.py              # Streamlit UI + result rendering
├── tests.py            # Quick CLI test runner
├── .env                # API keys (not committed to git)
├── requirements.txt    # Python dependencies
└── README.md
```

### File responsibilities

**`Agents.py`**

- Defines three specialist agents (`sked_agent`, `wexp_agent`, `salary_agent`).
- Wraps each agent in a `@tool`-decorated function so the supervisor can call them.
- Defines the supervisor agent (`sup_agent`) that orchestrates everything.
- Exports `get_Analysis(resume, job_desc)` — the single entry point.

**`app.py`**

- Streamlit UI with file upload (PDF, DOCX, TXT) and paste-text modes for both resume and job description.
- Calls `get_Analysis()` on button click.
- Parses the raw agent messages and renders a clean result dashboard.

---

## Tech Stack

| Layer | Technology |
|---|---|
| LLM | Google Gemini 2.5 Flash Lite (`google_genai:gemini-2.5-flash-lite`) |
| Agent framework | LangChain (`create_agent`) |
| Web search | DuckDuckGo (`langchain_community.tools.DuckDuckGoSearchRun`) |
| Knowledge base | Wikipedia (`langchain_community.retrievers.WikipediaRetriever`) |
| UI | Streamlit |
| PDF parsing | PyPDF |
| DOCX parsing | mammoth / python-docx |
| Config | python-dotenv |

---

## Setup & Installation

### 1. Clone the repository

```bash
git clone https://github.com/your-username/ResumeScreening.git
cd ResumeScreening
```

### 2. Create a virtual environment

```bash
python -m venv venv
source venv/bin/activate        # macOS / Linux
venv\Scripts\activate           # Windows
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

<details>
<summary>Don't have a requirements.txt yet? Install manually:</summary>

```bash
pip install streamlit langchain langchain-community langchain-google-genai \
            langchain-groq python-dotenv pypdf mammoth python-docx duckduckgo-search \
            wikipedia
```

</details>

### 4. Set up API keys

Create a `.env` file in the project root:

```env
GOOGLE_API_KEY=your_google_gemini_api_key_here
GROQ_API_KEY=your_groq_api_key_here          # optional, if using Groq models
```

> **Get a Gemini API key:** Visit [Google AI Studio](https://aistudio.google.com/app/apikey) → Create API key → Copy it here.

---

## Running the App

```bash
streamlit run app.py
```

Then open your browser to `http://localhost:8501`.

### Usage steps

1. **Upload or paste the resume** in the left panel (supports PDF, DOCX, TXT).
2. **Upload or paste the job description** in the right panel.
3. Click **🔍 Analyse**.
4. Wait ~20–40 seconds while the agents research and evaluate.
5. View the structured result: skill match %, experience fit %, salary range, and the final decision.

### Quick CLI test (no UI)

```bash
python tests.py
```

This runs a hardcoded sample resume and job description and prints the raw agent output to the terminal.

---

## Agent Architecture

### Supervisor agent — `sup_agent`

The top-level agent acts as a **senior recruiting manager**. It:

- Calls the three specialist tools in the correct order.
- Is instructed never to hallucinate tools outside the three it knows about.
- Makes a final binary decision (APPROVE / REJECT) with a 0–100 score only after reviewing all three signals.

### Skill agent — `sked_agent`

Evaluates technical skill and education alignment.

- Uses Wikipedia to verify broad skill/discipline context (e.g., confirming what "MLflow" or "LangChain" actually is).
- Returns: `MATCH %`, `MISSING []`, `RATING /10`, `NOTES`.

### Experience agent — `wexp_agent`

Evaluates work history, seniority, and domain relevance.

- Uses DuckDuckGo to look up companies mentioned in the resume (funding stage, industry, scale).
- Returns: `FIT %`, `COMPANIES []`, `ROLES []`, `RATING /10`, `NOTES`.

### Salary agent — `salary_agent`

Estimates market-aligned compensation for the role and location.

- Uses DuckDuckGo to find current salary data for the role and market.
- Returns: `RANGE`, `PERCENTAGE HIKE`, `CONFIDENCE`, `NOTES`.

---

## Example Output

```
MATCH: 75%
MISSING: [Kubernetes]
RATING: 8/10
NOTES: Strong match in Python/ML and preferred tools. Kubernetes listed as a skill but not required.

FIT: 95%
COMPANIES: [Cohere Health]
ROLES: [Senior ML Engineer]
RATING: 9/10
NOTES: Excellent seniority alignment. Production ML pipelines directly relevant.

RANGE: 28–38 LPA
CONFIDENCE: MEDIUM
NOTES: Aligned with Hyderabad market rates for 5+ years ML experience.

Decision: APPROVE
Score: 90 / 100
```

The Streamlit UI renders this as a clean dashboard with metric cards, badge indicators, and detail panels.

---

## Configuration

| Variable | File | Description |
|---|---|---|
| `MODEL` | `Agents.py` | LLM model string. Default: `google_genai:gemini-2.5-flash-lite` |
| `GOOGLE_API_KEY` | `.env` | Required for Gemini models |
| `GROQ_API_KEY` | `.env` | Required only if switching to a Groq-hosted model |

To switch to a different model, change the `MODEL` constant in `Agents.py`:

```python
# Examples
MODEL = "google_genai:gemini-2.5-flash-lite"   # default (fast, cheap)
MODEL = "google_genai:gemini-1.5-pro"           # higher quality, slower
MODEL = "groq:llama-3.1-70b-versatile"          # Groq alternative
```

---

## Known Limitations

- **DuckDuckGo rate limits** — the free DuckDuckGo search tool may occasionally return empty results or fail under heavy use. Consider swapping in SerpAPI or Tavily for production use.
- **Salary agent** — compensation estimates are approximate and depend on public data availability. Low-confidence results are labelled as such.
- **No memory between runs** — each call to `get_Analysis()` is stateless. Past analyses are not stored.
- **Resume parsing quality** — complex PDF layouts (multi-column, tables, graphics) may extract imperfectly. Plain-text or simple DOCX resumes work best.
- **Speed** — a full analysis takes 20–60 seconds due to three sequential agent calls with live web search.

---

## License

MIT — free to use, modify, and distribute.