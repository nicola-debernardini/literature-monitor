import time
import requests
from datetime import date, timedelta

BASE_URL = "https://api.biorxiv.org"
PAGE_SIZE = 100


def fetch_recent(days: int, categories: list[str]) -> list[dict]:
    """Fetch preprints posted in the last `days` days, filtered by category."""
    end = date.today()
    start = end - timedelta(days=days)
    start_str = start.strftime("%Y-%m-%d")
    end_str = end.strftime("%Y-%m-%d")

    category_set = {c.lower() for c in categories}
    papers = []
    cursor = 0

    while True:
        url = f"{BASE_URL}/details/biorxiv/{start_str}/{end_str}/{cursor}/json"
        resp = requests.get(url, timeout=30)
        resp.raise_for_status()
        data = resp.json()

        collection = data.get("collection", [])
        if not collection:
            break

        for paper in collection:
            if paper.get("category", "").lower() in category_set:
                papers.append(_normalize(paper))

        total = int(data.get("messages", [{}])[0].get("total", 0))
        cursor += PAGE_SIZE
        if cursor >= total:
            break

        time.sleep(0.5)

    return papers


def fetch_usage(doi: str) -> dict:
    """Return abstract_views and pdf_downloads for a bioRxiv DOI."""
    url = f"{BASE_URL}/usage/biorxiv/{doi}"
    try:
        resp = requests.get(url, timeout=15)
        resp.raise_for_status()
        data = resp.json()
        record = (data.get("collection") or [{}])[0]
        return {
            "abstract_views": int(record.get("abstract_views", 0)),
            "pdf_downloads": int(record.get("pdf_downloads", 0)),
        }
    except Exception:
        return {"abstract_views": 0, "pdf_downloads": 0}


def _normalize(paper: dict) -> dict:
    return {
        "source": "biorxiv",
        "doi": paper.get("doi", ""),
        "title": paper.get("title", "").strip(),
        "authors": paper.get("authors", ""),
        "date": paper.get("date", ""),
        "abstract": paper.get("abstract", "").strip(),
        "category": paper.get("category", ""),
        "version": int(paper.get("version", 1)),
        "published": paper.get("published", "NA"),
    }
