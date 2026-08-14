from dataclasses import dataclass


@dataclass(frozen=True)
class Dimension:
    key: str
    label: str
    focus: str
    guiding_questions: tuple[str, ...]


DIMENSIONS: tuple[Dimension, ...] = (
    Dimension(
        key="feasibility",
        label="Feasibility",
        focus="Can this realistically be built and launched by a small team?",
        guiding_questions=(
            "What would an MVP require in team, time, and budget?",
            "Are there regulatory, legal, or operational blockers in the likely launch markets?",
            "Have comparable products been launched by small teams — how long did it take them?",
            "What dependencies (data, partners, platforms) could block a launch?",
        ),
    ),
    Dimension(
        key="competitors",
        label="Competitors",
        focus="Who already serves this need, directly or indirectly?",
        guiding_questions=(
            "Which named companies/products compete directly? Include pricing where public.",
            "Which indirect alternatives do target users rely on today?",
            "What traction signals exist (funding, users, revenue, app-store ranks)?",
            "Where are the visible gaps in current offerings?",
        ),
    ),
    Dimension(
        key="market_state",
        label="Market & State of the Art",
        focus="Current state of the art and market dynamics.",
        guiding_questions=(
            "How large is the market (size, growth rate) per recent credible sources?",
            "What are the dominant trends and recent technology shifts in this space?",
            "Which notable entrants or funding rounds happened in the last ~18 months?",
            "Is the market consolidating, fragmenting, or still forming?",
        ),
    ),
    Dimension(
        key="technical_challenges",
        label="Technical Challenges",
        focus="The hard technical problems standing between idea and product.",
        guiding_questions=(
            "What are the genuinely hard technical problems (not routine engineering)?",
            "Which parts are build-vs-buy, and what does the buy side cost?",
            "What data, model, or infrastructure risks exist?",
            "What have practitioners publicly reported as the hardest part in similar builds?",
        ),
    ),
    Dimension(
        key="revenue_potential",
        label="Revenue Potential",
        focus="How much money could this realistically make?",
        guiding_questions=(
            "What are sanity-check TAM/SAM figures from credible sources?",
            "What is the evidence for willingness to pay, and at what price points?",
            "What revenue do comparable products actually report or estimate?",
            "What would a realistic year-1 to year-3 revenue trajectory look like?",
        ),
    ),
    Dimension(
        key="business_model",
        label="Business Model",
        focus="How this would make money and reach customers.",
        guiding_questions=(
            "Which pricing/packaging models work in this category (with examples)?",
            "What are the realistic acquisition channels and their typical CAC?",
            "What does a unit-economics sketch look like (price, cost to serve, margin)?",
            "Which business-model pivots have worked or failed for comparable products?",
        ),
    ),
)

DIMENSION_KEYS = tuple(d.key for d in DIMENSIONS)
DIMENSIONS_BY_KEY = {d.key: d for d in DIMENSIONS}
