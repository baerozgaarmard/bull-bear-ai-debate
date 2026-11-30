<div align="center">

<!-- Header -->
<img src="https://capsule-render.vercel.app/api?type=waving&color=0:3d0000,100:e5383b&height=210&section=header&text=Bull%20vs%20Bear&fontColor=ffffff&fontSize=52&fontAlignY=35&desc=AI%20Debate%20%C2%B7%20Real%20SEC%20Filings%20%C2%B7%20Local%20LLM&descAlignY=57&animation=fadeIn" width="100%" alt="Bull vs Bear AI Debate" />

<a href="https://git.io/typing-svg">
  <img src="https://readme-typing-svg.demolab.com?font=JetBrains+Mono&weight=600&size=20&pause=1000&color=E5383B&center=true&vCenter=true&width=680&lines=Two+AI+agents+argue+a+stock+%E2%80%94+bull+vs+bear;Every+number+from+live+SEC+EDGAR+filings;A+third+agent+judges.+No+figures+invented;Local+Ollama+LLM+%E2%80%94+no+API+key+needed" alt="Typing SVG" />
</a>

<br />

<p>
  <img src="https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.12" />
  <img src="https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/React-61DAFB?style=for-the-badge&logo=react&logoColor=black" alt="React" />
  <img src="https://img.shields.io/badge/Tests-21%2F21_passing-22c55e?style=for-the-badge" alt="Tests 21/21 passing" />
  <img src="https://img.shields.io/badge/No_API_key-Needed-e5383b?style=for-the-badge" alt="No API key needed" />
  <img src="https://img.shields.io/badge/License-MIT-1f2937?style=for-the-badge" alt="License MIT" />
</p>

<h5><i>⚡️ Fast prototypes, production-grade craft, zero boilerplate. The best code is the code that ships. ⚡️</i></h5>

</div>

### 🚀 Live demo

**[bull-bear-ai-debate-frontend.vercel.app](https://bull-bear-ai-debate-frontend.vercel.app)** — the UI, hosted on Vercel. The debate engine (FastAPI backend + local Ollama LLM) runs on your machine, so the hosted UI loads but a debate needs the backend — clone the repo and follow **Run it** below. Want the whole app live, not just the UI? The backend needs Ollama running next to it, so it needs a host that can run both (Railway with a Dockerfile, for example) — Vercel's serverless functions can't run either.

### 📸 Screenshots

![Debate setup — pick a ticker and run it](docs/screenshots/home.png)

![TSLA debate result — BEAR wins 26 vs 21, last close $400.00 (2026-11-27)](docs/screenshots/debate-result.png)

---

### 👋 About

```console
$ whoami
bull vs bear ai debate · fastapi + react + ollama · dehradun, in

$ focus --current
real sec filings · local llm debate · judged verdicts

$ cat /etc/motd
if a source is unreachable, the debate refuses to run — it never guesses.
```

Two AI agents argue for and against a stock using its **real SEC filings**,
and a third agent judges who won. Every number in the debate comes from a live
fetch — nothing is invented, and if a source is unreachable the debate refuses
to run instead of guessing.

---

### ⚡ What is real

| Piece | Source |
|---|---|
| Filings + excerpts | SEC EDGAR (`data.sec.gov` submissions API + filing documents). Excerpts are verbatim filing text, each labelled with form, filing date and accession number. |
| Prices | yfinance (Yahoo Finance), 6 months of daily closes. Falls back to Stooq's free daily CSV only if yfinance fails; the source is shown in the UI. |
| Debate + verdict | A real LLM. Default: local **Ollama `llama3.2:3b`** on your machine. Optional: Anthropic, only when `ANTHROPIC_API_KEY` is set. |

---

### 📊 Verified end-to-end (2026-11-30)

- **AAPL** — bull wins **26 vs 23**. 8 verbatim 10-K excerpts, 128 yfinance
  price points. Saved in `e2e-aapl.json`.
- **TSLA** — bear wins **26 vs 21**. Last close **$400.00 (2026-11-27)**.
  The bear won on the filing itself: repeated risk warnings, tariffs hitting
  the energy business harder than autos, near-term challenges. Saved in
  `e2e-tsla.json`.

---

### 🛠 Tech Stack

<div align="center">
  <img src="https://skillicons.dev/icons?i=python,fastapi,react,ts,vite,tailwind&perline=9" alt="Tech Stack" />
</div>

- Backend: Python 3.12, FastAPI, httpx, yfinance, pytest
- Frontend: React + TypeScript + Vite + Tailwind v4
  - [Motion](https://motion.dev) (`motion` package) — debate-turn entrances
  - [React Bits](https://reactbits.dev) — `SplitText` headline, via the shadcn registry (`@react-bits/SplitText-TS-TW`)
  - [Bklit UI](https://bklit.com) — `LineChart` (price) and `BarChart` (judge scorecard), via the shadcn registry (`@bklit/line-chart`, `@bklit/bar-chart`)
- LLM: Ollama (local) or Anthropic (key-gated)

---

### ▶ Run it

```bash
# 1. Ollama (one-time): install from https://ollama.com, then pull the model
ollama pull llama3.2:3b

# 2. Backend (port 8002)
cd backend
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app:app --port 8002

# 3. Frontend
cd frontend
npm install
npm run dev        # http://localhost:5173 (proxies /api to :8002)
```

Or build the frontend once: `npm run build` (output in `frontend/dist/`).

---

### 🔌 API

- `GET /health` — liveness + active LLM provider
- `GET /api/company/{ticker}` — filings, cited excerpts, price history
- `POST /api/debate` `{"ticker": "AAPL"}` — full debate: bull turn, bear turn,
  judge verdict with per-side scores (evidence_quality, filing_grounding,
  logic — each 0–10, total /30), excerpts, filings, prices

---

### ⚙ Configuration

| Variable | Meaning | Default |
|---|---|---|
| `OLLAMA_HOST` | Ollama base URL | `http://localhost:11434` |
| `OLLAMA_MODEL` | Local model | `llama3.2:3b` |
| `ANTHROPIC_API_KEY` | Enables the Anthropic provider | unset (Ollama is used) |
| `ANTHROPIC_MODEL` | Anthropic model — **required** when the key is set; no model name is guessed | — |

---

### 🧠 How the debate works

1. The ticker is resolved to its SEC CIK, and the latest 10-K/10-Q filings are
   fetched from EDGAR.
2. The filing HTML is stripped to text (scripts, tables, inline-XBRL headers
   and hidden blocks are dropped). Verbatim windows around whole-word
   keywords (revenue, margin, debt, risk, competition, …) become the excerpts;
   XBRL taxonomy noise and cover-page boilerplate are filtered out.
3. The Bull agent argues BUY and the Bear agent argues SELL/AVOID, each citing
   excerpts as `[n]` and forbidden from inventing figures.
4. The Judge scores both on a published rubric — evidence quality, filing
   grounding, logic — and returns JSON with a winner and reasons. If the
   judge's output is not valid JSON, the debate fails loudly (HTTP 502)
   instead of inventing a score.

---

### 🧪 Tests

```bash
cd backend && ../.venv/bin/python -m pytest tests -q
```

21 tests: EDGAR parsing (against a real AAPL submissions fixture saved from
`data.sec.gov`), HTML stripping and excerpt filtering, yfinance handling and
the Stooq fallback, judge-verdict parsing (valid, prose-wrapped, out-of-range,
missing JSON), debate structure with a stubbed LLM, and provider selection /
failure behaviour.

---

### ⚠ Known limits

- **Local LLM speed:** `llama3.2:3b` on a shared CPU takes minutes per
  debate (3 sequential generations). That is the honest cost of no API key;
  set `ANTHROPIC_API_KEY` + `ANTHROPIC_MODEL` for fast runs.
- **Excerpt selection is keyword-based**, not semantic: a filing's most
  important passage can be missed if it uses none of the keywords.
- **yfinance is rate-limited occasionally** by Yahoo; the Stooq fallback
  covers price history in that case (source is labelled).
- **EDGAR asks for max 10 requests/second**; the backend makes a handful of
  requests per debate and stays well under it.
- Port 8002 is the default; change it with `--port` if it clashes with
  another service on your machine.

---

<div align="center">
  <i>Built by <a href="https://github.com/baerozgaarmard">Ayush Bhatt</a> · Creative Engineer — Dehradun, IN</i>
</div>

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:3d0000,100:e5383b&height=120&section=footer" width="100%" />
