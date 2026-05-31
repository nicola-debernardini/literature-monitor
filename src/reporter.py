import os
from datetime import date


def build_report(
    papers_by_topic: dict[str, list[dict]],
    high_interest: list[dict],
    topics: list[dict],
    run_date: date,
) -> str:
    total = sum(len(v) for v in papers_by_topic.values())
    lines = [
        f"# Literature Monitor — {run_date.strftime('%B %d, %Y')}",
        "",
        f"**Sources scanned:** bioRxiv, PubMed  |  **Papers matched:** {total}  |  **High-interest:** {len(high_interest)}",
        "",
    ]

    if high_interest:
        lines += ["---", "", "## ⚡ High-Interest Picks", ""]
        for p in high_interest:
            lines.append(_format_paper(p))
        lines.append("")

    lines += ["---", ""]

    topic_map = {t["tag"]: t["name"] for t in topics}
    for topic in topics:
        tag = topic["tag"]
        section_papers = papers_by_topic.get(tag, [])
        if not section_papers:
            continue
        lines += [f"## {topic_map[tag]}", ""]
        for p in section_papers:
            lines.append(_format_paper(p))
        lines.append("")

    return "\n".join(lines)


def save_report(content: str, output_dir: str, run_date: date) -> str:
    os.makedirs(output_dir, exist_ok=True)
    path = os.path.join(output_dir, f"{run_date.strftime('%Y-%m-%d')}.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    return path


def _format_paper(paper: dict) -> str:
    doi = paper.get("doi", "")
    title = paper.get("title", "No title")
    link = f"https://doi.org/{doi}" if doi else "#"

    authors_raw = paper.get("authors", "")
    author_list = [a.strip() for a in authors_raw.replace(";", ",").split(",") if a.strip()]
    if len(author_list) > 3:
        authors_display = f"{author_list[0]} et al."
    else:
        authors_display = ", ".join(author_list)

    pub_date = paper.get("date", "")
    snippet = paper.get("abstract", "")[:220].rstrip()
    if len(paper.get("abstract", "")) > 220:
        snippet += "…"

    badges = _badges(paper)
    hi_flag = "⚡ " if paper.get("high_interest") else ""

    lines = [
        f"- {hi_flag}**[{title}]({link})** — {authors_display} ({pub_date})",
        f"  _{snippet}_",
    ]
    if badges:
        lines.append(f"  {badges}")
    lines.append("")
    return "\n".join(lines)


def _badges(paper: dict) -> str:
    parts = []
    source = paper.get("source", "")
    if source == "biorxiv":
        parts.append("`bioRxiv`")
        if paper.get("version", 1) > 1:
            parts.append(f"v{paper['version']}")
        if paper.get("published", "NA") not in ("NA", "", None):
            parts.append("✓ peer-reviewed")
    elif source == "pubmed":
        parts.append("`PubMed`")

    usage = paper.get("usage", {})
    if usage.get("abstract_views"):
        parts.append(f"Views: {usage['abstract_views']:,}")
    if usage.get("pdf_downloads"):
        parts.append(f"Downloads: {usage['pdf_downloads']:,}")

    altmetric = paper.get("altmetric")
    if altmetric and altmetric.get("score"):
        parts.append(f"Altmetric: {altmetric['score']:.0f}")

    return " | ".join(parts)
