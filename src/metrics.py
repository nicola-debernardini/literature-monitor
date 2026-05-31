from datetime import date, datetime
import requests

ALTMETRIC_URL = "https://api.altmetric.com/v1/doi"


def get_altmetric(doi: str) -> dict | None:
    """Return Altmetric score and tweet count for a DOI, or None if unavailable."""
    if not doi:
        return None
    try:
        resp = requests.get(f"{ALTMETRIC_URL}/{doi}", timeout=10)
        if resp.status_code == 404:
            return None
        resp.raise_for_status()
        data = resp.json()
        return {
            "score": data.get("score", 0),
            "tweets": data.get("cited_by_tweeters_count", 0),
        }
    except Exception:
        return None


def is_high_interest(
    paper: dict,
    usage: dict,
    altmetric: dict | None,
    cfg: dict,
    relevance_score: int = 0,
) -> bool:
    """Apply the four high-interest criteria from CLAUDE.md.

    Version/publication criteria only trigger when the paper already has
    meaningful relevance (score ≥ 3) to avoid flagging off-topic papers
    that happened to accumulate many revisions.
    """
    if usage.get("abstract_views", 0) >= cfg["min_abstract_views"]:
        return True
    if usage.get("pdf_downloads", 0) >= cfg["min_pdf_downloads"]:
        return True
    if altmetric and altmetric.get("score", 0) >= cfg["min_altmetric_score"]:
        try:
            posted = datetime.strptime(paper["date"], "%Y-%m-%d").date()
            if (date.today() - posted).days <= 14:
                return True
        except (ValueError, KeyError):
            pass
    if relevance_score >= 3:
        if paper.get("version", 1) >= cfg["min_versions"]:
            return True
        if paper.get("published", "NA") not in ("NA", "", None) and paper.get("source") == "biorxiv":
            return True
    return False
