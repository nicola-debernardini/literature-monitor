#!/usr/bin/env python3
"""
Literature monitoring pipeline for Metabioinfomics Lab.

Usage:
    python monitor.py [--days 14] [--config config.yaml] [--output reports/]
"""

import argparse
import sys
from datetime import date

import yaml

from src.fetchers.biorxiv import fetch_recent, fetch_usage
from src.fetchers.pubmed import search as pubmed_search, fetch_abstracts
from src.metrics import get_altmetric, is_high_interest
from src.scoring import score_paper, assign_topics, top_score
from src.reporter import build_report, save_report


def load_config(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def build_pubmed_query(topics: list[dict]) -> str:
    all_keywords = []
    for topic in topics:
        all_keywords.extend(topic["keywords"])
    unique = list(dict.fromkeys(all_keywords))
    terms = " OR ".join(f'"{kw}"' for kw in unique[:30])  # PubMed query limit
    return f"({terms}) AND (anaerobic digestion OR biogas OR biomethane)"


def run(days: int, config_path: str, output_dir: str) -> str:
    cfg = load_config(config_path)
    topics = cfg["topics"]
    fetch_cfg = cfg["fetch"]
    score_cfg = cfg["scoring"]
    hi_cfg = cfg["high_interest"]

    print(f"[1/5] Fetching bioRxiv preprints (last {days} days)...")
    biorxiv_papers = fetch_recent(days, fetch_cfg["biorxiv_categories"])
    print(f"      → {len(biorxiv_papers)} preprints in relevant categories")

    print("[2/5] Scoring bioRxiv papers and fetching usage stats for top hits...")
    scored_biorxiv = []
    for paper in biorxiv_papers:
        scores = score_paper(paper, topics, score_cfg["title_weight"])
        if top_score(scores) < score_cfg["min_score"]:
            continue
        assigned = assign_topics(scores, topics, score_cfg["min_score"])
        if not assigned:
            continue
        usage = fetch_usage(paper["doi"])
        altmetric = get_altmetric(paper["doi"])
        paper["usage"] = usage
        paper["altmetric"] = altmetric
        paper["assigned_topics"] = assigned
        paper["high_interest"] = is_high_interest(paper, usage, altmetric, hi_cfg, top_score(scores))
        scored_biorxiv.append(paper)

    print(f"      → {len(scored_biorxiv)} matched after scoring")

    print("[3/5] Fetching PubMed publications...")
    query = build_pubmed_query(topics)
    pmids = pubmed_search(query, days, max_results=80)
    pubmed_papers_raw = fetch_abstracts(pmids)
    print(f"      → {len(pubmed_papers_raw)} PubMed records fetched")

    print("[4/5] Scoring PubMed papers...")
    scored_pubmed = []
    existing_dois = {p["doi"] for p in scored_biorxiv if p["doi"]}
    for paper in pubmed_papers_raw:
        if paper["doi"] and paper["doi"] in existing_dois:
            continue  # deduplicate: already in bioRxiv results
        scores = score_paper(paper, topics, score_cfg["title_weight"])
        if top_score(scores) < score_cfg["min_score"]:
            continue
        assigned = assign_topics(scores, topics, score_cfg["min_score"])
        if not assigned:
            continue
        altmetric = get_altmetric(paper["doi"])
        paper["usage"] = {}
        paper["altmetric"] = altmetric
        paper["assigned_topics"] = assigned
        paper["high_interest"] = is_high_interest(paper, {}, altmetric, hi_cfg, top_score(scores))
        scored_pubmed.append(paper)

    print(f"      → {len(scored_pubmed)} matched after scoring and deduplication")

    all_papers = scored_biorxiv + scored_pubmed

    # Organise by topic
    papers_by_topic: dict[str, list[dict]] = {t["tag"]: [] for t in topics}
    for paper in all_papers:
        for tag in paper["assigned_topics"]:
            papers_by_topic[tag].append(paper)

    # Sort each section by date descending
    for tag in papers_by_topic:
        papers_by_topic[tag].sort(key=lambda p: p.get("date", ""), reverse=True)

    high_interest = sorted(
        [p for p in all_papers if p["high_interest"]],
        key=lambda p: p.get("date", ""),
        reverse=True,
    )

    print("[5/5] Building report...")
    run_date = date.today()
    content = build_report(papers_by_topic, high_interest, topics, run_date)
    path = save_report(content, output_dir, run_date)
    return path


def main():
    parser = argparse.ArgumentParser(description="Metabioinfomics Lab literature monitor")
    parser.add_argument("--days", type=int, default=14, help="Days to look back (default: 14)")
    parser.add_argument("--config", default="config.yaml", help="Path to config.yaml")
    parser.add_argument("--output", default="reports/", help="Output directory for reports")
    args = parser.parse_args()

    try:
        path = run(args.days, args.config, args.output)
        print(f"\nReport saved: {path}")
    except KeyboardInterrupt:
        print("\nAborted.")
        sys.exit(1)


if __name__ == "__main__":
    main()
