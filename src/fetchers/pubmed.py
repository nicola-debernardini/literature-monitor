import time
import xml.etree.ElementTree as ET
import requests

ESEARCH_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
EFETCH_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"
RATE_DELAY = 0.34  # stay under 3 req/s without API key


def search(query: str, days: int, max_results: int = 50) -> list[str]:
    """Return PMIDs matching `query` published within the last `days` days."""
    params = {
        "db": "pubmed",
        "term": query,
        "retmode": "json",
        "retmax": max_results,
        "sort": "pub date",
        "reldate": days,
        "datetype": "pdat",
    }
    resp = requests.get(ESEARCH_URL, params=params, timeout=30)
    resp.raise_for_status()
    time.sleep(RATE_DELAY)
    return resp.json().get("esearchresult", {}).get("idlist", [])


def fetch_abstracts(pmids: list[str]) -> list[dict]:
    """Fetch title, abstract, authors, and DOI for a list of PMIDs."""
    if not pmids:
        return []
    params = {
        "db": "pubmed",
        "id": ",".join(pmids),
        "rettype": "abstract",
        "retmode": "xml",
    }
    resp = requests.get(EFETCH_URL, params=params, timeout=60)
    resp.raise_for_status()
    time.sleep(RATE_DELAY)
    return _parse_xml(resp.text)


def _parse_xml(xml_text: str) -> list[dict]:
    root = ET.fromstring(xml_text)
    papers = []
    for article in root.findall(".//PubmedArticle"):
        medline = article.find("MedlineCitation")
        art = medline.find("Article") if medline is not None else None
        if art is None:
            continue

        title_el = art.find("ArticleTitle")
        title = "".join(title_el.itertext()).strip() if title_el is not None else ""

        abstract_el = art.find("Abstract/AbstractText")
        abstract = "".join(abstract_el.itertext()).strip() if abstract_el is not None else ""

        authors = _extract_authors(art)
        doi = _extract_doi(article)
        pub_date = _extract_date(medline)

        papers.append({
            "source": "pubmed",
            "doi": doi,
            "title": title,
            "authors": authors,
            "date": pub_date,
            "abstract": abstract,
            "category": "",
            "version": 1,
            "published": doi if doi else "NA",
        })
    return papers


def _extract_authors(art) -> str:
    names = []
    for author in art.findall("AuthorList/Author"):
        last = author.findtext("LastName", "")
        initials = author.findtext("Initials", "")
        if last:
            names.append(f"{last} {initials}".strip())
    return "; ".join(names)


def _extract_doi(article) -> str:
    for id_el in article.findall(".//ArticleId"):
        if id_el.get("IdType") == "doi":
            return id_el.text or ""
    return ""


def _extract_date(medline) -> str:
    for path in ("Article/Journal/JournalIssue/PubDate", "DateCompleted", "DateRevised"):
        el = medline.find(path) if medline is not None else None
        if el is not None:
            year = el.findtext("Year", "")
            month = el.findtext("Month", "01")
            day = el.findtext("Day", "01")
            if year:
                # Month may be abbreviated (e.g. "Jan") — keep as-is for display
                return f"{year}-{month}-{day}"
    return ""
