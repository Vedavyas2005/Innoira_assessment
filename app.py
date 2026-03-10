"""
app.py — Autonomous Research Agent · Streamlit UI
Keys loaded from .env or Streamlit Secrets — never exposed in UI.
"""

import os
import re
import time
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

# ── Must be first Streamlit call ─────────────────────────────────────────────
st.set_page_config(
    page_title="Research Agent",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─────────────────────────────────────────────────────────────────────────────
# MARKDOWN → HTML HELPERS
# ─────────────────────────────────────────────────────────────────────────────

def _inline(text: str) -> str:
    """Bold, italic, [Source N] pill rendering."""
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"\*(.+?)\*",     r"<em>\1</em>", text)
    text = re.sub(
        r"\[Source (\d+)\]",
        r'<cite>[S\1]</cite>',
        text,
    )
    return text

def md_to_html(text: str) -> str:
    lines, out, in_ul = text.split("\n"), [], False
    for line in lines:
        s = line.strip()
        if   line.startswith("### "): close_ul(out, in_ul); in_ul=False; out.append(f"<h3>{_inline(line[4:])}</h3>")
        elif line.startswith("## "):  close_ul(out, in_ul); in_ul=False; out.append(f"<h2>{_inline(line[3:])}</h2>")
        elif line.startswith("# "):   close_ul(out, in_ul); in_ul=False; out.append(f"<h1>{_inline(line[2:])}</h1>")
        elif s in ("---","***","___"):close_ul(out, in_ul); in_ul=False; out.append("<hr>")
        elif line.startswith("- ") or line.startswith("* "):
            if not in_ul: out.append("<ul>"); in_ul=True
            out.append(f"<li>{_inline(line[2:])}</li>")
        elif re.match(r"^\d+\.\s", line):
            if not in_ul: out.append("<ul>"); in_ul=True
            out.append(f"<li>{_inline(re.sub(r'^\\d+\\.\\s+','',line))}</li>")
        elif s == "":
            close_ul(out, in_ul); in_ul=False
        else:
            close_ul(out, in_ul); in_ul=False; out.append(f"<p>{_inline(line)}</p>")
    close_ul(out, in_ul)
    return "\n".join(out)

def close_ul(out, in_ul):
    if in_ul: out.append("</ul>")

# ─────────────────────────────────────────────────────────────────────────────
# STAGE CARD HTML
# ─────────────────────────────────────────────────────────────────────────────

def stage_card(label: str, role: str, status: str) -> str:
    BORDER = {"idle":"#1e2235","active":"#6366f1","done":"#22c55e","error":"#ef4444"}
    BG     = {"idle":"#13151f","active":"#1a1b35","done":"#0d2318","error":"#200f0f"}
    ICON   = {"idle":"○","active":"◉","done":"✓","error":"✕"}
    ICOLOR = {"idle":"#334155","active":"#818cf8","done":"#22c55e","error":"#ef4444"}
    LCOLOR = {"idle":"#475569","active":"#e2e8f0","done":"#e2e8f0","error":"#fca5a5"}
    b = BORDER[status]; bg = BG[status]
    ic = ICON[status]; icc = ICOLOR[status]; lc = LCOLOR[status]
    return (
        f'<div style="background:{bg};border:1.5px solid {b};border-radius:12px;'
        f'padding:16px 12px;text-align:center;transition:all .3s">'
        f'<div style="font-size:20px;color:{icc};font-weight:700;line-height:1">{ic}</div>'
        f'<div style="color:{lc};font-weight:700;font-size:14px;margin-top:8px">{label}</div>'
        f'<div style="color:#334155;font-size:11px;margin-top:3px;text-transform:uppercase;'
        f'letter-spacing:.05em">{role}</div>'
        f'</div>'
    )

# ─────────────────────────────────────────────────────────────────────────────
# CSS
# ─────────────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

*, *::before, *::after { box-sizing: border-box; }

html, body, .stApp {
    background: #0a0c12 !important;
    font-family: 'Inter', sans-serif !important;
}

/* ── Hide Streamlit chrome ── */
#MainMenu, footer, header { visibility: hidden; }
.block-container { padding: 2rem 2.5rem 4rem !important; max-width: 1300px; }

/* ── Sidebar ── */
section[data-testid="stSidebar"] {
    background: #0d0f18 !important;
    border-right: 1px solid #1a1d2e !important;
}
section[data-testid="stSidebar"] .block-container { padding: 1.5rem 1.2rem !important; }

/* ── Text area ── */
.stTextArea textarea {
    background: #11131d !important;
    border: 1.5px solid #1e2235 !important;
    border-radius: 12px !important;
    color: #e2e8f0 !important;
    font-family: 'Inter', sans-serif !important;
    font-size: 15px !important;
    line-height: 1.6 !important;
    padding: 14px 16px !important;
    resize: none !important;
    transition: border-color .2s !important;
}
.stTextArea textarea:focus {
    border-color: #6366f1 !important;
    box-shadow: 0 0 0 3px rgba(99,102,241,.15) !important;
}

/* ── Selectbox ── */
.stSelectbox > div > div {
    background: #11131d !important;
    border: 1.5px solid #1e2235 !important;
    border-radius: 12px !important;
    color: #94a3b8 !important;
}

/* ── Run button ── */
div[data-testid="stButton"] > button {
    background: linear-gradient(135deg, #6366f1 0%, #8b5cf6 100%) !important;
    color: #fff !important;
    border: none !important;
    border-radius: 12px !important;
    font-family: 'Inter', sans-serif !important;
    font-size: 15px !important;
    font-weight: 600 !important;
    padding: 0.65rem 1.5rem !important;
    letter-spacing: .01em !important;
    width: 100% !important;
    transition: opacity .2s, transform .1s !important;
    box-shadow: 0 4px 20px rgba(99,102,241,.35) !important;
}
div[data-testid="stButton"] > button:hover  { opacity: .87 !important; transform: translateY(-1px) !important; }
div[data-testid="stButton"] > button:active { transform: translateY(0) !important; }

/* ── Download button ── */
div[data-testid="stDownloadButton"] > button {
    background: #11131d !important;
    color: #818cf8 !important;
    border: 1.5px solid #2d3148 !important;
    border-radius: 10px !important;
    font-size: 13px !important;
    font-weight: 500 !important;
    padding: 0.45rem 1.2rem !important;
    width: auto !important;
    box-shadow: none !important;
}
div[data-testid="stDownloadButton"] > button:hover { border-color: #6366f1 !important; color: #a5b4fc !important; }

/* ── Divider ── */
hr { border: none !important; border-top: 1px solid #1a1d2e !important; margin: 1.5rem 0 !important; }

/* ── Log terminal ── */
.log-terminal {
    background: #070810;
    border: 1px solid #1a1d2e;
    border-radius: 12px;
    padding: 14px 18px;
    max-height: 240px;
    overflow-y: auto;
    font-family: 'JetBrains Mono','Fira Code','Courier New',monospace;
    font-size: 12px;
    line-height: 1.7;
    scrollbar-width: thin;
    scrollbar-color: #1e2235 transparent;
}
.log-terminal::-webkit-scrollbar { width: 4px; }
.log-terminal::-webkit-scrollbar-thumb { background: #1e2235; border-radius: 4px; }
.log-row { padding: 1px 0; }

/* ── Metric cards ── */
.metric-card {
    background: #0d0f18;
    border: 1px solid #1a1d2e;
    border-radius: 14px;
    padding: 20px 16px;
    text-align: center;
}
.metric-card .mv { font-size: 28px; font-weight: 700; color: #818cf8; line-height: 1; }
.metric-card .ml { font-size: 11px; font-weight: 500; color: #3d4663; margin-top: 6px;
                   text-transform: uppercase; letter-spacing: .08em; }

/* ── Confidence badges ── */
.badge { display:inline-flex; align-items:center; gap:5px; padding:4px 12px;
         border-radius:20px; font-size:12px; font-weight:600; letter-spacing:.03em; }
.badge-High   { background:rgba(34,197,94,.12);  color:#4ade80; border:1px solid rgba(34,197,94,.2); }
.badge-Medium { background:rgba(251,191,36,.10); color:#fbbf24; border:1px solid rgba(251,191,36,.2); }
.badge-Low    { background:rgba(239,68,68,.12);  color:#f87171; border:1px solid rgba(239,68,68,.2); }

/* ── Research brief ── */
.brief-wrap {
    background: #0d0f18;
    border: 1px solid #1a1d2e;
    border-radius: 16px;
    padding: 32px 36px;
    line-height: 1.85;
}
.brief-wrap h1 {
    color: #e2e8f0; font-size: 19px; font-weight: 700;
    border-bottom: 1px solid #1a1d2e; padding-bottom: 12px; margin: 0 0 20px;
}
.brief-wrap h2 { color: #a5b4fc; font-size: 16px; font-weight: 600; margin: 28px 0 8px; }
.brief-wrap h3 { color: #7dd3fc; font-size: 14px; font-weight: 600; margin: 20px 0 6px; }
.brief-wrap p  { color: #94a3b8; font-size: 14px; margin: 6px 0; }
.brief-wrap li { color: #94a3b8; font-size: 14px; margin: 4px 0; }
.brief-wrap ul { padding-left: 18px; margin: 6px 0; }
.brief-wrap hr { border: none; border-top: 1px solid #1a1d2e; margin: 16px 0; }
.brief-wrap strong { color: #cbd5e1; }
.brief-wrap cite {
    background: rgba(99,102,241,.15);
    color: #a5b4fc;
    border-radius: 5px;
    padding: 1px 7px;
    font-size: 11px;
    font-style: normal;
    font-weight: 600;
    border: 1px solid rgba(99,102,241,.25);
}

/* ── Source card ── */
.src-card {
    background: #0d0f18;
    border: 1px solid #1a1d2e;
    border-radius: 10px;
    padding: 12px 16px;
    margin-bottom: 8px;
    transition: border-color .2s;
}
.src-card:hover { border-color: #2d3148; }
.src-card .src-title { color: #cbd5e1; font-size: 13px; font-weight: 600; margin-bottom: 3px; }
.src-card a { color: #6366f1; text-decoration: none; font-size: 11.5px; word-break: break-all; }
.src-card a:hover { color: #818cf8; }
.src-card .src-meta { color: #2d3d55; font-size: 11px; margin-top: 4px; }

/* ── Query pills ── */
.qpill {
    background: #0d0f18;
    border: 1px solid #1a1d2e;
    border-radius: 8px;
    padding: 7px 12px;
    margin-bottom: 5px;
    font-size: 12.5px;
    color: #64748b;
    display: flex;
    align-items: center;
    gap: 8px;
}
.qpill::before { content:""; width:5px; height:5px; border-radius:50%;
                 background:#6366f1; flex-shrink:0; }

/* ── Section labels ── */
.section-label {
    font-size: 11px;
    font-weight: 600;
    color: #334155;
    text-transform: uppercase;
    letter-spacing: .1em;
    margin-bottom: 10px;
    margin-top: 4px;
}

/* ── Expander ── */
details summary { color: #475569 !important; font-size: 13px !important; }
</style>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
# SIDEBAR  (no API key inputs — loaded from .env / Streamlit Secrets)
# ─────────────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown(
        '<div style="font-size:22px;font-weight:700;color:#e2e8f0;letter-spacing:-.02em">'
        '🔍 Research Agent</div>'
        '<div style="font-size:12px;color:#334155;margin-top:3px;margin-bottom:20px">'
        'Autonomous · Multi-Agent · Web-Grounded</div>',
        unsafe_allow_html=True,
    )

    # ── Key status pills ──────────────────────────────────────────────────────
    def key_pill(label, ok):
        c = "#14532d" if ok else "#1c1a1a"
        tc = "#4ade80" if ok else "#334155"
        dot = "#22c55e" if ok else "#2d3148"
        return (f'<div style="display:flex;align-items:center;gap:7px;background:{c};'
                f'border-radius:8px;padding:5px 10px;margin-bottom:5px">'
                f'<div style="width:7px;height:7px;border-radius:50%;background:{dot}"></div>'
                f'<span style="color:{tc};font-size:12px;font-weight:500">{label}</span></div>')

    st.markdown(
        key_pill("Groq API",     bool(os.getenv("GROQ_API_KEY"))) +
        key_pill("Tavily API",   bool(os.getenv("TAVILY_API_KEY"))) +
        key_pill("LangSmith",    bool(os.getenv("LANGCHAIN_API_KEY"))),
        unsafe_allow_html=True,
    )

    st.markdown("<div style='height:20px'></div>", unsafe_allow_html=True)

    # ── Agent architecture ────────────────────────────────────────────────────
    st.markdown('<div class="section-label">Pipeline</div>', unsafe_allow_html=True)

    agents = [
        ("#22d3ee", "Planner",    "Breaks query into targeted search strategy"),
        ("#818cf8", "Researcher", "Runs searches · scrapes 3+ real URLs"),
        ("#34d399", "Writer",     "Synthesizes findings into a cited brief"),
    ]
    for color, name, desc in agents:
        st.markdown(
            f'<div style="background:#0d0f18;border:1px solid #1a1d2e;border-radius:10px;'
            f'padding:10px 13px;margin-bottom:7px">'
            f'<div style="display:flex;align-items:center;gap:8px">'
            f'<div style="width:8px;height:8px;border-radius:50%;background:{color};flex-shrink:0"></div>'
            f'<span style="color:#e2e8f0;font-size:13px;font-weight:600">{name}</span></div>'
            f'<div style="color:#334155;font-size:11.5px;margin-top:4px;padding-left:16px">{desc}</div>'
            f'</div>',
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)

    # ── Tools ─────────────────────────────────────────────────────────────────
    st.markdown('<div class="section-label">Tools</div>', unsafe_allow_html=True)
    for icon, label, sub in [
        ("⚡", "Groq · Llama 3.3 70B", "LLM backbone"),
        ("🔎", "Tavily Search API",     "Web search tool"),
        ("📄", "BeautifulSoup4",        "URL scraper tool"),
        ("📡", "LangSmith",             "Observability (opt.)"),
    ]:
        st.markdown(
            f'<div style="display:flex;align-items:center;gap:10px;padding:6px 0;'
            f'border-bottom:1px solid #0f111a">'
            f'<span style="font-size:14px;width:20px;text-align:center">{icon}</span>'
            f'<div><div style="color:#94a3b8;font-size:12.5px;font-weight:500">{label}</div>'
            f'<div style="color:#2d3d55;font-size:11px">{sub}</div></div>'
            f'</div>',
            unsafe_allow_html=True,
        )

# ─────────────────────────────────────────────────────────────────────────────
# HEADER
# ─────────────────────────────────────────────────────────────────────────────
st.markdown(
    '<h1 style="font-size:30px;font-weight:700;color:#e2e8f0;letter-spacing:-.03em;margin:0">'
    '🔍 Autonomous Research Agent</h1>'
    '<p style="color:#334155;font-size:14px;margin:6px 0 0">Enter any topic — the agent plans, '
    'searches the web, scrapes sources, and writes a fully cited research brief.</p>',
    unsafe_allow_html=True,
)
st.markdown("<hr>", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
# QUERY INPUT
# ─────────────────────────────────────────────────────────────────────────────
EXAMPLES = [
    "What are the latest advancements in AI memory systems for agents?",
    "How does retrieval augmented generation work and what are its limitations?",
    "What is the current state of humanoid robotics in 2025?",
    "Explain the latest techniques in LLM fine-tuning",
    "Best practices for deploying ML models in production",
    "How does agentic AI differ from traditional AI pipelines?",
]

q_col, ex_col = st.columns([3, 1])

with q_col:
    user_query = st.text_area(
        "query",
        placeholder="e.g.  What are the latest advancements in AI memory systems for agents?",
        height=90,
        label_visibility="collapsed",
    )

with ex_col:
    st.markdown("<div style='height:4px'></div>", unsafe_allow_html=True)
    pick = st.selectbox("examples", ["— example queries —"] + EXAMPLES,
                        label_visibility="collapsed")
    if pick != "— example queries —":
        user_query = pick

btn_col, _ = st.columns([1, 3])
with btn_col:
    run_clicked = st.button("Run Research Agent →", use_container_width=True)

# ─────────────────────────────────────────────────────────────────────────────
# SESSION STATE
# ─────────────────────────────────────────────────────────────────────────────
for k, v in [("result", None), ("log_rows", [])]:
    if k not in st.session_state:
        st.session_state[k] = v

# ─────────────────────────────────────────────────────────────────────────────
# PIPELINE
# ─────────────────────────────────────────────────────────────────────────────
def run_pipeline(query: str) -> None:
    if not os.getenv("GROQ_API_KEY") or not os.getenv("TAVILY_API_KEY"):
        st.error("API keys not configured. Add GROQ_API_KEY and TAVILY_API_KEY to your `.env` file or Streamlit Secrets.")
        return

    st.session_state.result   = None
    st.session_state.log_rows = []

    st.markdown("<hr>", unsafe_allow_html=True)

    # ── Stage cards ───────────────────────────────────────────────────────────
    st.markdown('<div class="section-label">Pipeline Stages</div>', unsafe_allow_html=True)
    c1, c2, c3 = st.columns(3, gap="small")
    sp = [c1.empty(), c2.empty(), c3.empty()]
    STAGES = [("📋 Planner", "search strategy"), ("🔎 Researcher", "search + scrape"), ("✍️ Writer", "synthesize")]

    def set_stage(i, status):
        sp[i].markdown(stage_card(STAGES[i][0], STAGES[i][1], status), unsafe_allow_html=True)

    for i in range(3): set_stage(i, "idle")

    # ── Live log ──────────────────────────────────────────────────────────────
    st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)
    st.markdown('<div class="section-label">Live Agent Log</div>', unsafe_allow_html=True)
    log_ph = st.empty()

    AGENT_C = {"Planner":"#22d3ee","Researcher":"#818cf8","Writer":"#34d399","Orchestrator":"#f59e0b"}
    LVL_C   = {"info":"#2d3d55","success":"#22c55e","warning":"#fbbf24","error":"#ef4444"}
    LVL_I   = {"info":"›","success":"✓","warning":"⚠","error":"✕"}

    def push(agent, action, detail="", level="info"):
        ts  = time.strftime("%H:%M:%S")
        ac  = AGENT_C.get(agent, "#64748b")
        lc  = LVL_C.get(level, "#2d3d55")
        ic  = LVL_I.get(level, "›")
        row = (
            f'<div class="log-row">'
            f'<span style="color:#1e2a3a">{ts}</span> '
            f'<span style="color:{lc}">{ic}</span> '
            f'<span style="color:{ac};font-weight:600"> {agent}</span>'
            f'<span style="color:#334155"> · {action}</span>'
            + (f'<span style="color:#1e2a3a"> — {detail}</span>' if detail else "")
            + "</div>"
        )
        st.session_state.log_rows.append(row)
        log_ph.markdown(
            '<div class="log-terminal">' + "".join(st.session_state.log_rows[-40:]) + "</div>",
            unsafe_allow_html=True,
        )

    # ── Tracer that writes to UI ──────────────────────────────────────────────
    from utils.tracer import AgentTracer

    class UITracer(AgentTracer):
        def log(self, agent, action, detail="", data=None, level="info"):
            push(agent, action, detail, level)

    tracer = UITracer()
    t0 = time.time()

    try:
        from agents.planner    import run_planner
        from agents.researcher import run_researcher
        from agents.writer     import run_writer

        set_stage(0, "active");  plan     = run_planner(query, tracer);               set_stage(0, "done")
        set_stage(1, "active");  research = run_researcher(plan, tracer, min_scraped=3); set_stage(1, "done")
        set_stage(2, "active");  result   = run_writer(plan, research, query, tracer); set_stage(2, "done")

        result["elapsed"] = round(time.time() - t0, 1)
        result["plan"]    = plan
        st.session_state.result = result
        push("Orchestrator", "Done", f"completed in {result['elapsed']}s", "success")

    except Exception as exc:
        for i in range(3): set_stage(i, "error")
        push("Orchestrator", "Failed", str(exc), "error")
        st.error(f"**Pipeline error:** {exc}")


# ── Trigger ───────────────────────────────────────────────────────────────────
if run_clicked:
    if user_query and user_query.strip():
        run_pipeline(user_query.strip())
    else:
        st.warning("Please enter a research query.")

# ─────────────────────────────────────────────────────────────────────────────
# RESULTS
# ─────────────────────────────────────────────────────────────────────────────
if st.session_state.result:
    r    = st.session_state.result
    plan = r.get("plan", {})

    st.markdown("<hr>", unsafe_allow_html=True)

    # ── Metrics ───────────────────────────────────────────────────────────────
    conf      = r.get("confidence", "Medium")
    conf_html = f'<span class="badge badge-{conf}">● {conf} confidence</span>'
    mc = st.columns(4, gap="small")

    for col, val, lbl in [
        (mc[0], f"{r.get('elapsed','—')}s",                      "Total Time"),
        (mc[1], str(len(plan.get("search_queries", []))),        "Searches Run"),
        (mc[2], str(len(r.get("sources", []))),                  "Sources Scraped"),
        (mc[3], conf_html,                                       "Confidence"),
    ]:
        col.markdown(
            f'<div class="metric-card"><div class="mv">{val}</div><div class="ml">{lbl}</div></div>',
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height:20px'></div>", unsafe_allow_html=True)

    # ── Brief + Meta ──────────────────────────────────────────────────────────
    brief_col, meta_col = st.columns([11, 5], gap="large")

    with brief_col:
        st.markdown('<div class="section-label">Research Brief</div>', unsafe_allow_html=True)
        st.markdown(
            f'<div class="brief-wrap">{md_to_html(r.get("brief",""))}</div>',
            unsafe_allow_html=True,
        )
        st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)
        st.download_button(
            "⬇  Download as Markdown",
            data=r.get("brief", ""),
            file_name=f"research_brief_{int(time.time())}.md",
            mime="text/markdown",
        )

    with meta_col:
        # Research plan
        st.markdown('<div class="section-label">Search Plan</div>', unsafe_allow_html=True)
        if plan.get("topic"):
            st.markdown(
                f'<div style="color:#e2e8f0;font-weight:600;font-size:14px;margin-bottom:4px">'
                f'{plan["topic"]}</div>',
                unsafe_allow_html=True,
            )
        if plan.get("rationale"):
            st.markdown(
                f'<div style="color:#334155;font-size:12px;margin-bottom:10px;line-height:1.5">'
                f'{plan["rationale"]}</div>',
                unsafe_allow_html=True,
            )
        for q in plan.get("search_queries", []):
            st.markdown(f'<div class="qpill">{q}</div>', unsafe_allow_html=True)

        st.markdown("<div style='height:20px'></div>", unsafe_allow_html=True)

        # Sources
        st.markdown('<div class="section-label">Sources Scraped</div>', unsafe_allow_html=True)
        for i, s in enumerate(r.get("sources", []), 1):
            title = (s.get("title") or "Untitled")[:60]
            url   = s.get("url", "#")
            chars = s.get("chars_extracted", 0)
            st.markdown(
                f'<div class="src-card">'
                f'<div class="src-title">[{i}] {title}</div>'
                f'<a href="{url}" target="_blank">{url[:55]}{"…" if len(url)>55 else ""}</a>'
                f'<div class="src-meta">{chars:,} characters extracted</div>'
                f'</div>',
                unsafe_allow_html=True,
            )

        # Failed
        failed = r.get("failed_urls", [])
        if failed:
            with st.expander(f"⚠ {len(failed)} unreachable URL(s)"):
                for f_ in failed:
                    st.markdown(
                        f'<div style="font-size:12px;color:#475569;margin-bottom:8px">'
                        f'<span style="color:#7f1d1d">✕</span> {f_["url"][:65]}<br>'
                        f'<span style="color:#1e2a3a">{f_.get("reason","")}</span></div>',
                        unsafe_allow_html=True,
                    )

# ─────────────────────────────────────────────────────────────────────────────
# EMPTY STATE
# ─────────────────────────────────────────────────────────────────────────────
if not st.session_state.result and not run_clicked:
    st.markdown("<div style='height:32px'></div>", unsafe_allow_html=True)

    # Agent cards row
    cards_html = ""
    for color, icon, name, role, desc in [
        ("#22d3ee", "📋", "Planner",    "Strategy",     "Reads your query and generates 4–5 targeted, varied search queries to cover the topic from every angle."),
        ("#818cf8", "🔎", "Researcher", "Data Gather",  "Executes all searches via Tavily, ranks URLs by relevance, then scrapes and extracts clean text from the top 3+ pages."),
        ("#34d399", "✍️", "Writer",     "Synthesis",    "Reads all scraped content and writes a structured research brief with executive summary, analysis, and inline [Source N] citations."),
    ]:
        cards_html += (
            f'<div style="background:#0d0f18;border:1px solid #1a1d2e;border-radius:16px;'
            f'padding:24px;flex:1;min-width:220px;max-width:320px">'
            f'<div style="display:flex;align-items:center;gap:10px;margin-bottom:12px">'
            f'<div style="width:10px;height:10px;border-radius:50%;background:{color}"></div>'
            f'<span style="color:#e2e8f0;font-weight:700;font-size:15px">{name}</span>'
            f'<span style="background:#0a0c12;color:#334155;font-size:10px;font-weight:600;'
            f'padding:2px 8px;border-radius:6px;text-transform:uppercase;letter-spacing:.06em">{role}</span>'
            f'</div>'
            f'<div style="color:#334155;font-size:13px;line-height:1.65">{desc}</div>'
            f'</div>'
        )

    st.markdown(
        f'<div style="display:flex;gap:16px;flex-wrap:wrap;justify-content:center">{cards_html}</div>',
        unsafe_allow_html=True,
    )

    st.markdown("<div style='height:32px'></div>", unsafe_allow_html=True)
    st.markdown(
        '<div style="text-align:center;color:#1e2a3a;font-size:13px">'
        'Type a query above and click <strong style="color:#6366f1">Run Research Agent →</strong>'
        '</div>',
        unsafe_allow_html=True,
    )