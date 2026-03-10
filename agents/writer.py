"""
agents/writer.py
Writer Agent — the synthesizer and communicator.

Takes raw research data and produces a structured, well-written research brief:
- Executive Summary
- Key Findings (with citations)
- Detailed Analysis per sub-question
- Confidence Assessment
- Sources
"""

import re
from utils.llm import call_llm
from utils.tracer import AgentTracer


WRITER_SYSTEM = """You are an expert research analyst and technical writer.
You synthesize information from multiple web sources into clear, accurate, and well-structured briefs.

You always:
- Write in clear, professional language
- Cite sources inline using [Source N] format
- Distinguish between confirmed facts and uncertain claims
- Highlight the most important findings prominently
- Are honest about gaps or limitations in the available data"""


def _build_context(plan: dict, research: dict) -> str:
    """Build the full context string from scraped pages to feed the Writer LLM."""
    context_parts = []

    # Add search quick-answers if available
    for sr in research.get("search_results", [])[:3]:
        qa = sr.get("quick_answer", "")
        if qa:
            context_parts.append(f"[Search Quick Answer for '{sr['query']}']\n{qa}")

    # Add scraped page content with numbered source labels
    for i, page in enumerate(research.get("scraped_pages", []), 1):
        header = f"[Source {i}: {page.get('title', 'Untitled')}]\nURL: {page['url']}\n"
        content = page.get("content", "")
        context_parts.append(header + content)

    return "\n\n" + "─" * 40 + "\n\n".join(context_parts)


def run_writer(plan: dict, research: dict, original_query: str, tracer: AgentTracer) -> dict:
    """
    Synthesize research into a structured brief.

    Args:
        plan: Planner output (topic, sub_questions, rationale).
        research: Researcher output (scraped pages, sources).
        original_query: The user's original question.
        tracer: AgentTracer for logging.

    Returns:
        dict with:
            - topic (str)
            - brief (str): full formatted research brief
            - sources (list): cited sources
            - confidence (str): confidence assessment
    """
    tracer.log("Writer", "Starting synthesis", f"{len(research.get('scraped_pages', []))} sources to analyze")

    context = _build_context(plan, research)
    sub_questions = plan.get("sub_questions", [original_query])
    sub_q_text = "\n".join(f"  {i+1}. {q}" for i, q in enumerate(sub_questions))

    prompt = f"""
You are writing a research brief to answer this query:
"{original_query}"

The research plan identified these sub-questions to address:
{sub_q_text}

Here is the gathered research data (content from {len(research.get('scraped_pages', []))} web sources):
{context}

Write a comprehensive research brief with this EXACT structure:

---
# Research Brief: {{topic}}

## Executive Summary
[2-3 sentences capturing the most important answer to the query]

## Key Findings
[5-7 bullet points of the most important findings, each with [Source N] citation]

## Detailed Analysis

### [Sub-question 1 as a heading]
[2-3 paragraph analysis with citations]

### [Sub-question 2 as a heading]
[2-3 paragraph analysis with citations]

### [Sub-question 3 as a heading]
[2-3 paragraph analysis with citations]

## Current Landscape & Trends
[What's happening right now, recent developments, what to watch]

## Confidence Assessment
[Rate your confidence: High/Medium/Low. Explain what data was strong, what was missing or uncertain]

## Sources
[Numbered list: Title — URL]
---

Rules:
- Use [Source N] inline citations throughout (N matches the source number in context)
- Be specific — include names, numbers, dates where found in the sources
- If sources conflict, note the disagreement
- Do NOT make up information not found in the sources
- Keep the tone professional and analytical
"""

    tracer.log("Writer", "Synthesizing brief", "calling LLM (this may take ~15s)")
    brief = call_llm(prompt, system=WRITER_SYSTEM, temperature=0.3, max_tokens=4096)

    # Extract confidence level for metadata
    confidence = "Medium"
    if "confidence: high" in brief.lower() or "high confidence" in brief.lower():
        confidence = "High"
    elif "confidence: low" in brief.lower() or "low confidence" in brief.lower():
        confidence = "Low"

    tracer.log("Writer", "Brief complete",
               f"{len(brief)} characters written", level="success")

    return {
        "topic": plan.get("topic", original_query),
        "brief": brief,
        "sources": research.get("sources", []),
        "confidence": confidence,
        "failed_urls": research.get("failed_urls", []),
    }