"""
agents/planner.py
Planner Agent — the brain of the pipeline.

Given a user query, it:
1. Breaks the topic into sub-questions.
2. Generates specific search queries for each.
3. Returns a structured research plan.
"""

import json
import re
from utils.llm import call_llm
from utils.tracer import AgentTracer


PLANNER_SYSTEM = """You are an expert research planner. Your job is to analyze a research question
and create a comprehensive search plan to gather information from the web.

You think carefully about:
- What aspects of the topic need to be covered
- What specific search queries will yield the best results
- How many searches are needed (typically 3-5 for thorough coverage)

Always respond with valid JSON only. No markdown, no explanation outside the JSON."""


def run_planner(query: str, tracer: AgentTracer) -> dict:
    """
    Given a user query, produce a structured research plan.

    Args:
        query: The user's research question.
        tracer: AgentTracer instance for logging.

    Returns:
        dict with:
            - topic (str): cleaned topic title
            - sub_questions (list[str]): aspects to investigate
            - search_queries (list[str]): actual search strings to use
            - rationale (str): why this plan covers the topic well
    """
    tracer.log("Planner", "Analyzing query", query)

    prompt = f"""
User research query: "{query}"

Create a research plan to thoroughly answer this query using web searches.

Return ONLY this JSON structure (no markdown, no extra text):
{{
  "topic": "Clean title for this research topic",
  "sub_questions": [
    "Specific aspect 1 to investigate",
    "Specific aspect 2 to investigate",
    "Specific aspect 3 to investigate"
  ],
  "search_queries": [
    "specific search query 1",
    "specific search query 2",
    "specific search query 3",
    "specific search query 4",
    "specific search query 5"
  ],
  "rationale": "One sentence explaining why these searches cover the topic well"
}}

Rules:
- Make search queries specific and varied (don't repeat keywords)
- Cover recent developments, technical details, and practical applications
- 4-5 search queries is ideal
"""

    tracer.log("Planner", "Generating research plan", "calling LLM")

    raw = call_llm(prompt, system=PLANNER_SYSTEM, temperature=0.1)

    # Parse JSON — strip any accidental markdown fences
    cleaned = re.sub(r"```json|```", "", raw).strip()

    try:
        plan = json.loads(cleaned)
    except json.JSONDecodeError:
        # Fallback: extract JSON block manually
        match = re.search(r"\{.*\}", cleaned, re.DOTALL)
        if match:
            plan = json.loads(match.group())
        else:
            # Last resort: build basic plan from query
            tracer.log("Planner", "JSON parse failed — using fallback plan", level="warning")
            plan = {
                "topic": query,
                "sub_questions": [query],
                "search_queries": [
                    query,
                    f"{query} latest 2024 2025",
                    f"{query} overview and examples",
                ],
                "rationale": "Fallback plan due to parsing error.",
            }

    tracer.log(
        "Planner", "Plan ready",
        f"{len(plan.get('search_queries', []))} searches planned",
        level="success"
    )

    return plan