"""
RAG service — ChromaDB vector store + PubMed/Semantic Scholar integration.
"""
import os
from dataclasses import dataclass
from typing import Optional
import httpx
from app.config import settings


@dataclass
class Article:
    """A scientific article with metadata."""
    pmid: str
    title: str
    abstract: str
    url: str
    journal: str
    year: int
    relevance: float = 0.0


def get_chroma_client():
    """Get a ChromaDB client with file-based persistence."""
    try:
        import chromadb
        from chromadb.config import Settings as ChromaSettings
    except ImportError:
        return None

    chroma_path = settings.chromadb_path
    os.makedirs(chroma_path, exist_ok=True)

    return chromadb.Client(ChromaSettings(
        chroma_api_impl="local",
        persist_directory=chroma_path,
    ))


def search_chroma(query: str, top_k: int = 5) -> list[dict]:
    """
    Search ChromaDB for relevant articles.
    Returns list of article dicts with 'title', 'url', 'abstract', 'relevance'.
    """
    client = get_chroma_client()
    if client is None:
        return []

    try:
        collection = client.get_collection("scientific_articles")
        results = collection.query(
            query_texts=[query],
            n_results=top_k,
        )

        articles = []
        if results and results.get("documents"):
            for i, doc in enumerate(results["documents"][0]):
                meta = results["metadatas"][0][i] if results.get("metadatas") else {}
                articles.append({
                    "title": meta.get("title", "Unknown"),
                    "url": meta.get("url", ""),
                    "abstract": doc[:500],
                    "relevance": 1.0 - (i * 0.1),  # Mock relevance score
                })
        return articles
    except Exception:
        return []


def add_to_chroma(articles: list[Article]):
    """Add articles to ChromaDB for future retrieval."""
    client = get_chroma_client()
    if client is None:
        return

    try:
        collection = client.get_or_create_collection("scientific_articles")

        ids = [a.pmid for a in articles]
        documents = [a.abstract for a in articles]
        metadatas = [
            {
                "title": a.title,
                "url": a.url,
                "journal": a.journal,
                "year": a.year,
            }
            for a in articles
        ]

        collection.add(ids=ids, documents=documents, metadatas=metadatas)
    except Exception:
        pass


async def search_pubmed(query: str, max_results: int = 5) -> list[Article]:
    """
    Search PubMed for scientific articles using E-utilities.
    Requires NCBI email configured.
    """
    if not settings.ncbi_email:
        return []

    try:
        from Bio import Entrez
        Entrez.email = settings.ncbi_email

        async with httpx.AsyncClient() as client:
            # ESearch
            search_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
            search_params = {
                "db": "pubmed",
                "term": query,
                "retmax": max_results,
                "retmode": "json",
            }
            search_resp = await client.get(search_url, params=search_params)
            search_data = search_resp.json()
            ids = search_data.get("esearchresult", {}).get("idlist", [])

            if not ids:
                return []

            # EFetch
            fetch_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"
            fetch_params = {
                "db": "pubmed",
                "id": ",".join(ids),
                "retmode": "xml",
            }
            fetch_resp = await client.get(fetch_url, params=fetch_params)
            # Simple XML parsing for article data
            # In production, use xml.etree.ElementTree
            articles = _parse_pubmed_xml(fetch_resp.text, ids)
            return articles
    except Exception:
        return []


def _parse_pubmed_xml(xml_text: str, ids: list[str]) -> list[Article]:
    """Parse PubMed XML response into Article objects."""
    articles = []
    try:
        import xml.etree.ElementTree as ET
        root = ET.fromstring(xml_text)
        for pubmed_article in root.findall(".//PubmedArticle"):
            pmid_el = pubmed_article.find(".//PMID")
            pmid = pmid_el.text if pmid_el is not None else ""
            if pmid not in ids:
                continue

            title_el = pubmed_article.find(".//ArticleTitle")
            title = title_el.text if title_el is not None else "Unknown"

            abstract_el = pubmed_article.find(".//AbstractText")
            abstract = abstract_el.text if abstract_el is not None else ""

            journal_el = pubmed_article.find(".//Journal/Title")
            journal = journal_el.text if journal_el is not None else ""

            year_el = pubmed_article.find(".//PubDate/Year")
            year = int(year_el.text) if year_el is not None else 2020

            url = f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/"

            articles.append(Article(
                pmid=pmid,
                title=title,
                abstract=abstract[:1000],
                url=url,
                journal=journal,
                year=year,
            ))
    except Exception:
        pass

    return articles


async def search_semantic_scholar(query: str, max_results: int = 5) -> list[Article]:
    """
    Search Semantic Scholar for scientific articles.
    Uses the free REST API.
    """
    if not settings.semanticscholar_api_key:
        # Use without API key (limited)
        url = "https://api.semanticscholar.org/graph/v1/paper/search"
        params = {
            "query": query,
            "limit": max_results,
            "fields": "title,abstract,year,venue,url",
        }
    else:
        url = "https://api.semanticscholar.org/graph/v1/paper/search"
        params = {
            "query": query,
            "limit": max_results,
            "fields": "title,abstract,year,venue,url",
        }

    try:
        async with httpx.AsyncClient() as client:
            headers = {"x-api-key": settings.semanticscholar_api_key} if settings.semanticscholar_api_key else {}
            resp = await client.get(url, params=params, headers=headers, timeout=10)
            resp.raise_for_status()
            data = resp.json()

            articles = []
            for item in data.get("data", []):
                if not item.get("abstract"):
                    continue
                articles.append(Article(
                    pmid=f"ss:{item.get('paperId', '')}",
                    title=item.get("title", "Unknown"),
                    abstract=item["abstract"][:1000],
                    url=item.get("url", ""),
                    journal=item.get("venue", ""),
                    year=item.get("year", 2020),
                ))
            return articles
    except Exception:
        return []


async def rag_search(query: str, top_k: int = 5) -> list[Article]:
    """
    Combined RAG search: ChromaDB first, then live search if insufficient results.
    Caches new results to ChromaDB.
    """
    # Try ChromaDB first
    chroma_results = search_chroma(query, top_k)

    if len(chroma_results) >= 3:
        return [
            Article(
                pmid="",
                title=r["title"],
                abstract=r["abstract"],
                url=r["url"],
                journal="",
                year=0,
                relevance=r["relevance"],
            )
            for r in chroma_results
        ]

    # Not enough results, try live search
    pubmed_results = await search_pubmed(query, top_k)
    scholar_results = await search_semantic_scholar(query, top_k)

    all_articles = pubmed_results + scholar_results
    # Deduplicate by title
    seen_titles = set()
    unique_articles = []
    for a in all_articles:
        if a.title.lower() not in seen_titles:
            seen_titles.add(a.title.lower())
            unique_articles.append(a)

    # Cache new results
    if unique_articles:
        add_to_chroma(unique_articles)

    return unique_articles[:top_k]


# Initial indexing topics for pre-loading the knowledge base
INDEX_TOPICS = [
    "HRV guided training periodization endurance athletes",
    "marathon tapering strategies performance",
    "sleep quality endurance athletic performance",
    "carbohydrate periodization marathon runners",
    "overtraining syndrome HRV markers",
    "running economy cadence stride length optimization",
    "heart rate variability recovery monitoring athletes",
    "running injury prevention evidence-based",
    "high intensity interval training aerobic capacity",
    "fatigue detection training load management",
]


async def initial_indexing():
    """
    Perform initial indexing of scientific literature into ChromaDB.
    Should be called once on first startup.
    """
    client = get_chroma_client()
    if client is None:
        return

    try:
        collection = client.get_collection("scientific_articles")
        if collection.count() > 0:
            # Already indexed
            return
    except Exception:
        pass

    # Index from Semantic Scholar first (free, no API key needed for basic)
    for topic in INDEX_TOPICS:
        try:
            articles = await search_semantic_scholar(topic, max_results=5)
            if articles:
                add_to_chroma(articles)
        except Exception:
            continue
