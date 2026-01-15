"""
AI Agent Tools for RTAI Slack Bot

This module defines tools/functions that the AI agent can call.
"""

import json
import logging
import os
import requests
from typing import Optional
from slack_sdk.web import WebClient
from slack_bolt import BoltContext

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
    }
]
