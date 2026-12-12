import requests
import os

from langchain_core.tools import tool
from langchain_tavily import TavilySearch
from dotenv import load_dotenv
from bs4 import BeautifulSoup
from readability import Document
import trafilatura
import re

load_dotenv()

@tool
def web_search(query: str) -> str:
    """Perform a web search using TavilySearch."""
    tavily_api_key = os.getenv("TAVILY_API_KEY")
    if not tavily_api_key:
        raise ValueError("Set TAVILY_API_KEY in the .env file to use web search.")

    results = TavilySearch(max_results=5).invoke({"query": query})
    if "error" in results:
        error = results["error"]
        raise RuntimeError(f"Tavily search failed: {error}") from error

    out=[]
    for r in results['results']:
        out.append(
            f"Title: {r['title']}\nURL: {r['url']}\nSnippet: {r['content'][:300]}\n"
        )
    return "\n".join(out)

@tool
def scrape_url(url:str)->str:
    """Scrape the content of a URL and 
    Uses multiple extraction strategies for better readability"""

    headers={
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko)"
            " Chrome/58.0.3029.110 Safari/537.3"
        ),
        "Accept-Language": "en-US,en;q=0.9",
        "Referrer": "https://www.google.com/",
        }
    try:
        #--------------Fetch the page content----------------
        response = requests.get(
            url, 
            headers=headers, 
            timeout=15
        )
        response.raise_for_status()
        html_content = response.text

        #--------------Strategy1-> trafilatura extraction----------------
        extracted=trafilatura.extract(
            html_content, 
            include_comments=False, 
            include_tables=False
        )

        if extracted and len(extracted.strip())>200:
            cleaned=re.sub(r'\s+', ' ', extracted)
            return cleaned[:5000]  # Return first 5000  characters

        
        # ──────────────────────────────────────────────────
        # Strategy 2 → readability
        # ──────────────────────────────────────────────────
        doc = Document(html_content)
        clean_html = doc.summary()

        soup = BeautifulSoup(clean_html, "html.parser")

        for tag in soup([
            "script",
            "style",
            "nav",
            "footer",
            "header",
            "aside",
            "form"
        ]):
            tag.decompose()

        text = soup.get_text(separator=" ", strip=True)

        if text and len(text.strip()) > 200:
            cleaned = re.sub(r'\s+', ' ', text)
            return cleaned[:5000]

        # ──────────────────────────────────────────────────
        # Strategy 3 → fallback full page extraction
        # ──────────────────────────────────────────────────
        soup = BeautifulSoup(html_content, "html.parser")

        for tag in soup([
            "script",
            "style",
            "nav",
            "footer",
            "header",
            "aside",
            "form"
        ]):
            tag.decompose()

        text = soup.get_text(separator=" ", strip=True)

        cleaned = re.sub(r'\s+', ' ', text)

        if cleaned:
            return cleaned[:5000]

        return "Could not extract meaningful content from the page."

    except requests.exceptions.Timeout:
        return "Request timed out while scraping the URL."

    except requests.exceptions.HTTPError as e:
        return f"HTTP error occurred: {str(e)}"

    except Exception as e:
        return f"Could not scrape URL: {str(e)}"