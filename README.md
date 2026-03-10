# 🔍 Autonomous Research Agent

> A multi-agent AI system that independently searches the web, scrapes real sources, and synthesizes a fully cited research brief — from a single natural language query.

**Live Demo → [research-agent.streamlit.app](https://innoiraassessment-kq7ewwo96mnd5xzxcotss7.streamlit.app)**

---

## The Problem It Solves

Researching any topic today means opening 10 tabs, reading through noise, manually pulling out facts, and trying to synthesize it all into something coherent. It takes 30–60 minutes for a decent research brief. This agent does it in under 30 seconds — autonomously, with citations, and with zero human input after the query.

---

## Architecture

```
                        User Query
                            │
                            ▼
              ┌─────────────────────────┐
              │       ORCHESTRATOR      │
              │        (app.py)         │
              └────────────┬────────────┘
                           │
           ┌───────────────┼───────────────┐
           ▼               ▼               ▼
   ┌──────────────┐ ┌──────────────┐ ┌──────────────┐
   │   PLANNER    │ │  RESEARCHER  │ │    WRITER    │
   │    Agent     │ │    Agent     │ │    Agent     │
   │              │ │              │ │              │
   │ Breaks query │ │ Runs searches│ │ Synthesizes  │
   │ into 4-5     │ │ via Tavily + │ │ all sources  │
   │ targeted     │ │ scrapes 3+   │ │ into a cited │
   │ searches     │ │ URLs         │ │ brief        │
   └──────────────┘ └──────┬───────┘ └──────────────┘
                           │
                  ┌────────┴────────┐
                  ▼                 ▼
          ┌────────────┐   ┌──────────────┐
          │   Tavily   │   │ BeautifulSoup│
          │ Search API │   │  URL Scraper │
          └────────────┘   └──────────────┘
                           │
                           ▼
              ┌─────────────────────────┐
              │   Research Brief        │
              │   • Executive Summary   │
              │   • Key Findings        │
              │   • Detailed Analysis   │
              │   • Cited Sources       │
              │   • Confidence Rating   │
              └─────────────────────────┘
```

---

## Agents — What Each One Does

### 📋 Planner Agent (`agents/planner.py`)
Receives the raw user query and thinks strategically before any searching begins. Makes **one LLM call** (temp=0.1 for determinism) to produce a structured JSON plan:
- A clean topic title
- 3 sub-questions that break the topic into investigable angles
- 4–5 varied, specific search queries designed to avoid overlap and maximize coverage
- A rationale explaining the search strategy

The Planner never touches the web. It only thinks.

### 🔎 Researcher Agent (`agents/researcher.py`)
The data engine. **Zero LLM calls** — pure tool execution:
1. Runs every search query through the **Tavily Search tool** (5 results per query)
2. Deduplicates all returned URLs across queries
3. Filters out paywalls and login walls (Twitter, LinkedIn, Facebook etc.)
4. Ranks remaining URLs by Tavily relevance score
5. Scrapes top URLs using the **BeautifulSoup scraper tool** until 3+ succeed
6. Handles every failure gracefully — timeouts, 403s, 500s, empty pages

### ✍️ Writer Agent (`agents/writer.py`)
Receives all scraped content and makes **one LLM call** (temp=0.3 for natural prose) with the full research context. Produces a structured brief with:
- Executive Summary (2–3 sentences)
- Key Findings (5–7 bullets with `[Source N]` citations)
- Detailed Analysis per sub-question
- Current Landscape & Trends
- Confidence Assessment (High / Medium / Low with reasoning)
- Numbered source list

---

## Tools

| Tool | File | API / Library | Purpose |
|---|---|---|---|
| `web_search` | `tools/search_tool.py` | Tavily API | Searches the web, returns ranked results with relevance scores |
| `scrape_url` | `tools/scraper_tool.py` | requests + BeautifulSoup4 | Fetches a URL, strips nav/ads/scripts, returns clean readable text |

---

## Tech Stack

| Component | Technology | Why |
|---|---|---|
| LLM | Groq — `llama-3.3-70b-versatile` | ~10× faster than OpenAI on custom LPU hardware. Free tier. |
| Web Search | Tavily API | Built for LLM agents. Returns clean structured content, not raw HTML. |
| Web Scraping | BeautifulSoup4 + lxml | Lightweight, reliable, handles messy real-world HTML |
| Observability | LangSmith (optional) | Full trace of every LLM call — prompts, tokens, latency |
| UI | Streamlit | Fast to deploy, clean for demos |
| Config | python-dotenv | Keys from `.env` or Streamlit Secrets — never in code |

---

## Project Structure

```
research-agent/
│
├── app.py                  # Streamlit UI — main entry point
├── main.py                 # CLI runner (no UI)
│
├── agents/
│   ├── __init__.py
│   ├── planner.py          # Planner Agent — search strategy
│   ├── researcher.py       # Researcher Agent — search + scrape loop
│   └── writer.py           # Writer Agent — synthesis + brief
│
├── tools/
│   ├── __init__.py
│   ├── search_tool.py      # Tavily web search tool
│   └── scraper_tool.py     # URL content scraper
│
├── utils/
│   ├── __init__.py
│   ├── llm.py              # Groq LLM client wrapper
│   └── tracer.py           # AgentTracer + LangSmith integration
│
├── .streamlit/
│   └── config.toml         # Dark theme + server config
│
├── requirements.txt
├── .env.example            # Key names — copy to .env and fill in
├── PROPOSAL.md             # Product proposal (Part B)
└── README.md
```

---

## Setup & Run

### 1. Clone

```bash
git clone https://github.com/yourusername/research-agent.git
cd research-agent
```

### 2. Install

```bash
pip install -r requirements.txt
```

### 3. Configure Keys

```bash
cp .env.example .env
```

Fill in `.env`:

```env
# Required
GROQ_API_KEY=gsk_...        # https://console.groq.com  (free)
TAVILY_API_KEY=tvly-...     # https://app.tavily.com    (free — 1000 searches/month)

# Optional — LangSmith observability
LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=ls__...   # https://smith.langchain.com (free)
LANGCHAIN_PROJECT=autonomous-research-agent
```

### 4. Run — Streamlit UI

```bash
streamlit run app.py
```

Open **http://localhost:8501**

### 4b. Run — CLI

```bash
python main.py "What are the latest advancements in AI memory systems for agents?"
```

---

## Deploy to Streamlit Cloud (Free Public URL)

1. Push repo to GitHub
2. Go to [share.streamlit.io](https://share.streamlit.io) → **New app** → select repo → `app.py`
3. Under **Settings → Secrets**, add:
   ```toml
   GROQ_API_KEY = "gsk_..."
   TAVILY_API_KEY = "tvly-..."
   ```
4. Click **Deploy** — live URL in ~60 seconds

---

## Example Output

**Query:** *"What are the latest advancements in AI memory systems for agents?"*

**Pipeline log:**
```
11:42:03  ✓  [Planner]     Plan ready — 5 searches planned          +1.8s
11:42:06  ✓  [Researcher]  Searches complete — 23 unique URLs found  +5.1s
11:42:10  ✓  [Researcher]  Scraped ✓ — MemGPT paper (arxiv.org)     +6.2s
11:42:12  ✓  [Researcher]  Scraped ✓ — LangChain memory docs        +8.4s
11:42:14  ✓  [Researcher]  Scraped ✓ — research blog (lilianweng)   +10.1s
11:42:15  ✓  [Researcher]  Research complete — 5 pages, 1 failed    +11.4s
11:42:27  ✓  [Writer]      Brief complete — 3,241 characters         +23.2s
11:42:27  ✓  [Orchestrator] Done — completed in 24.1s
```

**Output brief sections:**
- Executive Summary
- Key Findings (7 bullets, each cited)
- Detailed Analysis — 3 sub-questions answered
- Current Landscape & Trends
- Confidence: **High**
- 5 sources listed

---

## Error Handling

Every failure is caught and logged — the pipeline never crashes mid-run.

| Failure | Behaviour |
|---|---|
| Search API error | Logs warning, skips that query, continues |
| URL timeout (10s) | Logs to `failed_urls`, tries next URL |
| HTTP 403 / 500 | Same as above |
| Empty page content | Skips, tries next |
| < 3 pages scraped | Proceeds with available data, noted in brief |
| LLM JSON parse error | Falls back to basic plan, logs warning |
| Missing API key | Exits immediately with clear error message |

---

## Observability

With LangSmith configured, every LLM call is traced automatically — no code changes needed. View at **smith.langchain.com** → project: `autonomous-research-agent`.

Each trace captures: agent name, full prompt, model, temperature, token count, latency, full response.

---

## What I'd Improve With More Time

1. **Streaming output** — Stream the Writer's response token-by-token into the UI so users see the brief being written live rather than waiting ~15s for the complete response.

2. **Semantic query caching** — Cache embeddings of past queries in a vector store so near-duplicate research requests (same topic, slightly different wording) return instantly from cache instead of re-running the full pipeline.

---

## Assignment Requirements — Checklist

| Requirement | Status | Where |
|---|---|---|
| Natural language input | ✅ | `app.py`, `main.py` |
| Multiple autonomous searches | ✅ | `agents/researcher.py` — 4-5 queries |
| Visit + extract 3+ URLs | ✅ | `tools/scraper_tool.py` |
| Structured output with citations | ✅ | `agents/writer.py` |
| Web search tool | ✅ | `tools/search_tool.py` (Tavily) |
| URL scraper tool | ✅ | `tools/scraper_tool.py` (BS4) |
| Agentic loop (plan→search→read→synthesize) | ✅ | `main.py` orchestrator |
| Error handling | ✅ | All tools + agents |
| README + example run | ✅ | This file |
| **Bonus:** Multi-agent design | ✅ | Planner + Researcher + Writer |
| **Bonus:** LangSmith observability | ✅ | `utils/tracer.py` |
