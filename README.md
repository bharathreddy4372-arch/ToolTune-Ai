# ToolTune — LLM Tool Selection Evaluation & Optimization Platform

> **AI Developer Infrastructure · Agent Reliability · Evaluation & Optimization SaaS**  
> Measure, evaluate, and systematically optimize LLM agent tool-selection descriptions without modifying model weights.

---

## 1. Overview

ToolTune transforms tool descriptions from untested prompt text into versioned, measurable engineering artifacts.

Developers frequently define LLM tools with vague or overlapping descriptions, causing:
- Incorrect tool routing and unnecessary tool invocations.
- Failure to call appropriate available tools.
- High latency, token waste, and unpredictable agent behavior.

ToolTune provides:
1. **Reproducible Benchmarks**: 200 labeled queries across 10 tools, with deliberate semantic confusion pairs and abstention (no-tool) queries.
2. **Multi-round Optimization Engine**: Analyzes failure patterns and generates description rewrites with sharp negative boundaries (`"Do NOT use for..."`).
3. **Regression Prevention Gates**: Strict per-tool and overall validation thresholds preventing newly broken queries.
4. **Held-Out Test Set Integrity**: Final candidate evaluation on untouched test set with zero leakage.
5. **Production Full-Stack**:
   - Python Core Engine + Typer/Rich CLI
   - FastAPI REST API + SQLAlchemy Async SQLite / PostgreSQL
   - Next.js 16 App Router + Tailwind CSS Dark UI Dashboard

---

## 2. Architecture & Components

```
ToolTune/
├── core/                         # Core Python evaluation & optimization engine
│   ├── models.py                 # Pydantic schemas (ToolDefinition, TestCase, Candidate, Metrics)
│   ├── dataset.py                # Dataset manager (Train/Val/Test split validation, leakage detection)
│   ├── evaluator.py              # Evaluator (Accuracy, Macro Accuracy, No-Tool Abstention, Latency p50/p95)
│   ├── analyzer.py               # Structured failure & confusion pattern analyzer
│   ├── optimizer.py              # Iterative optimization loop & stopping conditions
│   ├── regression.py             # Regression test gates & acceptance policies
│   ├── exporter.py               # Export system (OpenAI tools, JSON, Markdown, CI JSON, CSV)
│   └── providers/                # Model adapters
│       ├── simulated.py          # Deterministic realistic simulation (offline / zero-cost)
│       └── openai_provider.py    # OpenAI function-calling adapter (BYOK)
├── benchmark_data/               # Curated 10 tools & 200 labeled queries
│   ├── tools_v1.json             # 10 tools with baseline descriptions
│   └── benchmark_queries.json    # 200 queries (120 Train, 40 Val, 40 Test)
├── cli/                          # CLI tool (`tooltune evaluate`, `tooltune optimize`, etc.)
│   └── main.py
├── backend/                      # FastAPI Application (Production SaaS Backend)
│   └── app/
│       ├── main.py               # FastAPI entrypoint, lifespan seeding, CORS
│       ├── database.py           # SQLAlchemy async engine & sessionmaker
│       ├── models/entities.py    # ORM models (Projects, Tools, Datasets, Experiments, Candidates)
│       ├── schemas/api_schemas.py# Request/Response schemas
│       ├── services/             # Background experiment worker & data seeding
│       └── api/v1/               # REST API endpoints
├── frontend/                     # Next.js 16 App Router Dashboard
│   ├── src/app/                  # Pages, layout, dark theme tokens
│   └── src/components/           # MetricsOverview, ConfusionHeatmap, DiffViewer, LineageTree, etc.
└── tests/                        # Comprehensive test suite (8 passed)
```

---

## 3. Quickstart

### 3.1 Python Core & CLI

1. **Activate the environment**:
   ```powershell
   .venv\Scripts\activate
   ```

2. **Inspect Benchmark Dataset & Split Validation**:
   ```powershell
   python -m cli.main benchmark-stats
   ```

3. **Run Baseline Evaluation**:
   ```powershell
   python -m cli.main evaluate --split validation
   ```

4. **Run Full Optimization Pipeline**:
   ```powershell
   python -m cli.main optimize --iterations 3 --candidates 3 --export-dir exports
   ```

---

### 3.2 FastAPI REST Backend

Start the API server on port 8000:
```powershell
.venv\Scripts\uvicorn.exe backend.app.main:app --reload --port 8000
```
Interactive API documentation: `http://localhost:8000/docs`

---

### 3.3 Next.js Web Dashboard

Start the frontend application on port 3000:
```powershell
cd frontend
npm run dev
```
Open `http://localhost:3000` in your browser.

---

## 4. Benchmark Dataset Design (PRD Section 6)

The standard benchmark includes **10 tools** and **200 labeled test cases**:
- **Tools**:
  `search_web`, `search_documents`, `query_database`, `get_weather`, `get_calendar_events`, `create_calendar_event`, `send_email`, `search_email`, `calculate`, `get_stock_price`.
- **Partitioning**:
  - **Train**: 120 queries (60%)
  - **Validation**: 40 queries (20%)
  - **Held-Out Test**: 40 queries (20%)
- **Deliberate Confusion Pairs**:
  - `search_email` vs `search_documents`
  - `get_calendar_events` vs `create_calendar_event`
  - `search_web` vs `search_documents`
  - `calculate` vs `query_database`
  - `get_stock_price` vs `search_web`
- **Abstention Queries (`NO_TOOL`)**:
  Conversational queries, general knowledge, writing assistance, translation.

---

## 5. Running Tests

Run the complete test suite:
```powershell
.venv\Scripts\python.exe -m pytest -v tests/
```
All unit tests and API integration tests pass with zero warnings.

---

## 6. Generated Artifacts

When `tooltune optimize` executes, it exports:
- `openai_tools.json`: Standard OpenAI function declarations with optimized descriptions.
- `optimized_tool_collection.json`: Complete versioned ToolTune collection.
- `evaluation_report.md`: Markdown audit report detailing metrics progression and description diffs.
- `ci_result.json`: Machine-readable CI artifact with regression gate verdict.
- `candidates_progression.csv`: Lineage tracking accuracy and token metrics per round.
