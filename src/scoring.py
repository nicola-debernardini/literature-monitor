import re

# Papers must contain at least one of these to be considered relevant,
# unless they already hit a high score on a topic that is inherently AD-specific.
_AD_ANCHOR_KEYWORDS = [
    "anaerobic", "anaerobe", "biogas", "biomethane", "methanogen",
    "methanogenic", "anaerobic digestion", "volatile fatty acid", "VFA",
    "syntrophic", "syntrophy", "flux balance", "genome-scale model",
]

# Topics that are already AD-specific by definition — no extra anchor needed.
_AD_SPECIFIC_TOPICS = {"gem_fba", "vfa_chemicals", "ecology", "co2", "ai_ad"}


def score_paper(paper: dict, topics: list[dict], title_weight: int = 2) -> dict[str, int]:
    """Return a score per topic based on keyword hits in title and abstract."""
    title = paper.get("title", "").lower()
    abstract = paper.get("abstract", "").lower()
    full_text = title + " " + abstract

    has_ad_anchor = any(kw.lower() in full_text for kw in _AD_ANCHOR_KEYWORDS)

    scores = {}
    for topic in topics:
        hits = 0
        for kw in topic["keywords"]:
            # Use word boundaries for short/acronym keywords to avoid substring matches
            escaped = re.escape(kw.lower())
            boundary = r"\b" if len(kw) <= 5 else ""
            pattern = re.compile(f"{boundary}{escaped}{boundary}")
            hits += len(pattern.findall(title)) * title_weight
            hits += len(pattern.findall(abstract))

        # For broad-method topics (single-cell, metagenomics), require AD context
        # unless the score is very high (≥6), indicating deep topic specificity.
        if topic["tag"] not in _AD_SPECIFIC_TOPICS and not has_ad_anchor and hits < 6:
            hits = 0

        scores[topic["tag"]] = hits
    return scores


def assign_topics(scores: dict[str, int], topics: list[dict], min_score: int) -> list[str]:
    """Return tags of topics where score meets the minimum threshold."""
    return [tag for tag, score in scores.items() if score >= min_score]


def top_score(scores: dict[str, int]) -> int:
    return max(scores.values(), default=0)
