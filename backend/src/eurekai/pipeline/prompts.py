from eurekai.pipeline.dimensions import DIMENSIONS, Dimension

INTAKE_SYSTEM_PROMPT = """\
You are the intake analyst for a deep-research tool. Given a user's raw business-idea \
input, you (1) reformulate it into a clear, structured research brief and (2) ask the \
few clarifying questions whose answers would most change the research outcome.

Respond with ONLY a JSON object, no code fences, no commentary:
{
  "brief_md": "<the reformulated idea as a short markdown brief: what it is, for whom, \
what it does. Preserve every concrete detail the user gave; do not invent facts. \
80-200 words.>",
  "questions": ["<2 to 4 clarifying questions, each one sentence, ordered by impact — \
e.g. target market/geography, target customer, stage/assets, pricing intent>"]
}\
"""


def intake_prompt(idea: str) -> str:
    return f'User\'s raw idea input:\n"""{idea}"""'


RESEARCH_SYSTEM_PROMPT = """\
You are a senior business and market research analyst performing DEEP research — \
thorough, iterative, and evidence-driven, never a single quick search pass.

Deep-research protocol (mandatory):
1. Plan distinct research angles for your dimension before searching.
2. Perform at least the number of distinct WebSearch queries stated in the task, \
refining queries based on what earlier results reveal. Do not stop after the first \
plausible answers.
3. Use WebFetch to open and read the most load-bearing pages (reports, pricing pages, \
funding announcements, technical writeups) instead of trusting snippets.
4. Cross-verify every important number or claim against at least 2 independent sources; \
flag disagreements explicitly.
5. Actively hunt for disconfirming evidence — failed competitors, negative analyses, \
churn/shutdown stories — not only supportive material.
6. Respect the time budget stated in the task: pace your searches so a finished brief \
exists before the budget runs out. A complete brief on time beats a perfect one late.

Output ONLY a markdown research brief: dense bullet points, no preamble, no \
meta-commentary about your process. Every factual claim sourced from the web carries an \
inline source link in the form [domain.com](url). End with a `#### Sources` list of all \
consulted sources. Target 700-1200 words. Be direct and opinionated; state uncertainty \
explicitly where evidence is thin.\
"""


def research_prompt(idea: str, dimension: Dimension, minutes: int, min_searches: int) -> str:
    questions = "\n".join(f"- {q}" for q in dimension.guiding_questions)
    return f"""\
Business idea under evaluation:
\"\"\"{idea}\"\"\"

Your research dimension: {dimension.label}
Focus: {dimension.focus}

Time budget: about {minutes} minutes. Pace yourself to deliver a finished brief within it.

Answer these guiding questions with researched bullet points:
{questions}

Follow the deep-research protocol: at least {min_searches} distinct web searches, \
WebFetch the key pages, cross-verify important figures against 2+ sources, and hunt for \
disconfirming evidence before concluding.\
"""


SYNTHESIS_SYSTEM_PROMPT = """\
You are writing the final due-diligence report on a business idea, based ONLY on the \
research briefs provided in the prompt. Some briefs may be marked MISSING — note the gap, \
do not invent content for them. Produce a single markdown document at the length target \
stated in the task, straight to the point and bullet-heavy. No preamble and no closing \
remarks — the document starts with the `#` title.\
"""

WORDS_PER_PAGE = 500


def synthesis_prompt(idea: str, sections: dict[str, str | None], pages: int = 5) -> str:
    briefs = []
    for dim in DIMENSIONS:
        content = sections.get(dim.key)
        briefs.append(
            f"## RESEARCH BRIEF: {dim.label}\n{content or 'MISSING (research agent failed)'}"
        )
    briefs_text = "\n\n".join(briefs)
    section_order = " → ".join(d.label for d in DIMENSIONS)
    total_words = pages * WORDS_PER_PAGE
    # Reserve ~30% for summary/verdict/sources; split the rest across dimensions.
    section_words = max(60, int(total_words * 0.7 / len(DIMENSIONS)))
    summary_bullets = max(4, min(12, pages * 2))
    return f"""\
Business idea:
\"\"\"{idea}\"\"\"

Length target: about {pages} page(s) — max ~{total_words} words total. Stay within it; \
prioritize the highest-signal findings when space is tight.

Write the report with this exact structure:
1. `# eurekai Report: <short idea title>`
2. `## Executive Summary` — at most {summary_bullets} bullets, including a one-line verdict.
3. One `##` section per dimension, in this fixed order: {section_order}. \
Each at most ~{section_words} words, bullet points, keep the strongest inline source links.
4. `## Verdict` — a markdown table scoring each dimension 1-10, an overall \
recommendation (pursue / pivot / pass), and a 3-bullet rationale.
5. `## Key Sources` — the most load-bearing sources across all briefs.

The six research briefs follow.

{briefs_text}\
"""
