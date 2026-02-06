"""
AI Agent Tools for RTAI Slack Bot

This module defines tools/functions that the AI agent can call.
"""

import json
import logging
import os
import re
import requests
from typing import Optional
from slack_sdk.web import WebClient
from slack_bolt import BoltContext
from bs4 import BeautifulSoup
from urllib.parse import urlparse, urljoin

from app.slack_ops import build_channel_history_as_combined_text
from app.openai_ops import generate_slack_thread_summary
from app.env import OPENAI_TIMEOUT_SECONDS


# Global storage for context during function execution
# This is a workaround since OpenAI function calls need to be stateless
_current_context = None
_current_client = None
_current_logger = None


def set_agent_context(context: BoltContext, client: WebClient, logger: logging.Logger):
    """Set the current execution context for agent tools."""
    global _current_context, _current_client, _current_logger
    _current_context = context
    _current_client = client
    _current_logger = logger


def summarize_channel(days: int = 7) -> str:
    """
    Summarize the channel messages from the last X days.

    Args:
        days: Number of days to look back (default: 7)

    Returns:
        A summary of the channel messages in JSON format
    """
    try:
        if _current_context is None or _current_client is None:
            return json.dumps({
                "error": "Context not available",
                "message": "Unable to access Slack context"
            })

        # Validate days parameter
        if days < 1:
            days = 7
        if days > 365:
            days = 365  # Cap at 1 year

        # Fetch channel history
        channel_content, message_count = build_channel_history_as_combined_text(
            context=_current_context,
            client=_current_client,
            channel=_current_context.channel_id,
            days=days,
        )

        if message_count == 0:
            return json.dumps({
                "success": False,
                "message": f"No messages found in the last {days} days.",
                "days": days,
                "message_count": 0
            })

        # Create prompt for summarization
        prompt = f"Please summarize the following channel messages from the last {days} days:\n\n{channel_content}"

        # Generate summary using OpenAI
        openai_api_key = _current_context.get("OPENAI_API_KEY")
        summary = generate_slack_thread_summary(
            context=_current_context,
            logger=_current_logger,
            openai_api_key=openai_api_key,
            prompt=prompt,
            thread_content="",
            timeout_seconds=OPENAI_TIMEOUT_SECONDS,
        )

        return json.dumps({
            "success": True,
            "summary": summary,
            "days": days,
            "message_count": message_count,
            "channel_id": _current_context.channel_id
        })

    except Exception as e:
        _current_logger.exception(f"Error in summarize_channel tool: {e}")
        return json.dumps({
            "error": str(e),
            "success": False
        })


def get_top_news(max_articles: int = 5) -> str:
    """
    Get top AI-related news from Hacker News.
    Fetches trending stories from the HN front page and filters for AI-related content.

    Args:
        max_articles: Maximum number of articles to return (1-20)

    Returns:
        JSON string with AI news articles from Hacker News
    """
    try:
        max_articles = max(1, min(max_articles, 20))  # Clamp between 1 and 20

        # Use Hacker News Algolia API to get front page stories
        # No API key required!
        # Fetch front page stories (trending stories ranked by HN algorithm)
        url = "https://hn.algolia.com/api/v1/search"
        params = {
            "tags": "front_page",  # Get actual front page stories
            "hitsPerPage": 100  # Get enough to filter for AI content
        }

        response = requests.get(url, params=params, timeout=10)

        if response.status_code != 200:
            return json.dumps({
                "success": False,
                "error": f"Hacker News API returned status {response.status_code}",
                "message": response.text
            })

        data = response.json()
        hits = data.get("hits", [])

        # AI-related keywords to filter stories
        ai_keywords = [
            ' ai ', ' ai.', ' ai,', ' ai:', ' ai-', "'ai ", # AI as separate word
            'openai', 'claude', 'gemini', 'grok', ' llm', 'chatgpt',
            'machine learning', 'neural network', 'deepmind', 'anthropic',
            ' gpt-', ' gpt ', 'artificial intelligence', 'deep learning',
            'transformer', ' ml ', 'large language model'
        ]

        # Filter for AI-related stories
        ai_stories = []
        for hit in hits:
            title_lower = " " + hit.get("title", "").lower() + " "
            url_lower = " " + (hit.get("url") or "").lower() + " "
            # Check if title or URL contains AI-related keywords
            if any(keyword in title_lower or keyword in url_lower for keyword in ai_keywords):
                ai_stories.append(hit)

        # Format articles for better readability
        formatted_articles = []
        for hit in ai_stories[:max_articles]:  # Limit to requested amount
            # For stories without external URLs (Ask HN, Show HN text posts),
            # use the HN discussion URL as the main URL
            external_url = hit.get("url")
            hn_url = f"https://news.ycombinator.com/item?id={hit.get('objectID')}"

            formatted_articles.append({
                "title": hit.get("title"),
                "url": external_url or hn_url,
                "is_discussion": not bool(external_url),  # True for Ask HN, Show HN text posts
                "points": hit.get("points", 0),
                "author": hit.get("author"),
                "num_comments": hit.get("num_comments", 0),
                "created_at": hit.get("created_at"),
                "hn_url": hn_url
            })

        return json.dumps({
            "success": True,
            "source": "Hacker News Front Page",
            "total_results": len(formatted_articles),
            "articles": formatted_articles,
            "note": f"Filtered from {len(ai_stories)} AI-related stories on front page"
        })

    except requests.Timeout:
        return json.dumps({
            "success": False,
            "error": "Request to Hacker News API timed out"
        })
    except Exception as e:
        if _current_logger:
            _current_logger.exception(f"Error in get_top_news tool: {e}")
        return json.dumps({
            "error": str(e),
            "success": False
        })


def web_search(query: str, max_results: int = 5) -> str:
    """
    Search the web using DuckDuckGo HTML search.
    Returns search results with titles, URLs, and snippets.

    Args:
        query: The search query string
        max_results: Maximum number of results to return (1-10)

    Returns:
        JSON string with search results
    """
    try:
        max_results = max(1, min(max_results, 10))  # Clamp between 1 and 10

        # DuckDuckGo HTML search (no API key required)
        headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        }

        url = "https://html.duckduckgo.com/html/"
        params = {
            'q': query
        }

        response = requests.post(url, data=params, headers=headers, timeout=10)

        if response.status_code != 200:
            return json.dumps({
                "success": False,
                "error": f"Search request failed with status {response.status_code}",
                "query": query
            })

        # Parse HTML results
        soup = BeautifulSoup(response.text, 'lxml')
        results = []

        # Find all search result containers
        result_divs = soup.find_all('div', class_='result')

        for result_div in result_divs[:max_results]:
            try:
                # Extract title and URL
                title_elem = result_div.find('a', class_='result__a')
                if not title_elem:
                    continue

                title = title_elem.get_text(strip=True)
                url = title_elem.get('href', '')

                # Extract snippet
                snippet_elem = result_div.find('a', class_='result__snippet')
                snippet = snippet_elem.get_text(strip=True) if snippet_elem else ""

                results.append({
                    "title": title,
                    "url": url,
                    "snippet": snippet
                })
            except Exception as e:
                if _current_logger:
                    _current_logger.debug(f"Error parsing search result: {e}")
                continue

        return json.dumps({
            "success": True,
            "query": query,
            "num_results": len(results),
            "results": results
        })

    except requests.Timeout:
        return json.dumps({
            "success": False,
            "error": "Search request timed out",
            "query": query
        })
    except Exception as e:
        if _current_logger:
            _current_logger.exception(f"Error in web_search tool: {e}")
        return json.dumps({
            "error": str(e),
            "success": False,
            "query": query
        })


def browse_url(url: str, max_length: int = 5000) -> str:
    """
    Fetch and extract text content from a web page.
    Useful for reading articles, documentation, or any web content.

    Args:
        url: The URL to fetch and read
        max_length: Maximum length of text to return (default: 5000 characters)

    Returns:
        JSON string with the page title and extracted text content
    """
    try:
        # Validate URL
        parsed = urlparse(url)
        if not parsed.scheme or not parsed.netloc:
            return json.dumps({
                "success": False,
                "error": "Invalid URL format",
                "url": url
            })

        # Fetch the page
        headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        }

        response = requests.get(url, headers=headers, timeout=15)
        response.raise_for_status()

        # Parse HTML
        soup = BeautifulSoup(response.content, 'lxml')

        # Extract title
        title = soup.title.string if soup.title else "No title"
        title = title.strip()

        # Remove script and style elements
        for element in soup(['script', 'style', 'nav', 'footer', 'header', 'aside']):
            element.decompose()

        # Get text content
        text = soup.get_text(separator='\n', strip=True)

        # Clean up text: remove excessive whitespace
        lines = [line.strip() for line in text.splitlines()]
        lines = [line for line in lines if line]  # Remove empty lines
        text = '\n'.join(lines)

        # Limit length
        if len(text) > max_length:
            text = text[:max_length] + "... [truncated]"

        return json.dumps({
            "success": True,
            "url": url,
            "title": title,
            "content": text,
            "content_length": len(text)
        })

    except requests.Timeout:
        return json.dumps({
            "success": False,
            "error": "Request timed out while fetching the URL",
            "url": url
        })
    except requests.HTTPError as e:
        return json.dumps({
            "success": False,
            "error": f"HTTP error: {e.response.status_code}",
            "url": url
        })
    except Exception as e:
        if _current_logger:
            _current_logger.exception(f"Error in browse_url tool: {e}")
        return json.dumps({
            "error": str(e),
            "success": False,
            "url": url
        })


# OpenAI function definitions
functions = [
    {
        "name": "summarize_channel",
        "description": "Summarize the messages in the current Slack channel from the last X days. Use this when users ask for a summary, recap, or want to know what happened in the channel.",
        "parameters": {
            "type": "object",
            "properties": {
                "days": {
                    "type": "integer",
                    "description": "The number of days to look back for messages. Default is 7 days. Can be 1-365.",
                    "default": 7,
                    "minimum": 1,
                    "maximum": 365
                }
            },
            "required": []
        }
    },
    {
        "name": "get_top_news",
        "description": "Get top AI-related news from Hacker News. Searches for stories about artificial intelligence, machine learning, LLMs, and related topics. Returns high-quality, community-curated tech news with points and discussion links. Use this when users ask for AI news, tech news, or what's happening in AI.",
        "parameters": {
            "type": "object",
            "properties": {
                "max_articles": {
                    "type": "integer",
                    "description": "Maximum number of articles to return (1-20)",
                    "default": 5,
                    "minimum": 1,
                    "maximum": 20
                }
            },
            "required": []
        }
    },
    {
        "name": "web_search",
        "description": "Search the web for information using DuckDuckGo. Returns search results with titles, URLs, and snippets. Use this when you need to find current information, research topics, or answer questions that require up-to-date information from the web.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "The search query to look up on the web"
                },
                "max_results": {
                    "type": "integer",
                    "description": "Maximum number of search results to return (1-10)",
                    "default": 5,
                    "minimum": 1,
                    "maximum": 10
                }
            },
            "required": ["query"]
        }
    },
    {
        "name": "browse_url",
        "description": "Fetch and read the text content from a specific URL. Extracts the main text content from web pages, articles, documentation, or any other web content. Use this when you need to read detailed information from a specific webpage that was found through search or provided by the user.",
        "parameters": {
            "type": "object",
            "properties": {
                "url": {
                    "type": "string",
                    "description": "The full URL to fetch and read (must include http:// or https://)"
                },
                "max_length": {
                    "type": "integer",
                    "description": "Maximum length of text content to return in characters",
                    "default": 5000,
                    "minimum": 1000,
                    "maximum": 10000
                }
            },
            "required": ["url"]
        }
    }
]
