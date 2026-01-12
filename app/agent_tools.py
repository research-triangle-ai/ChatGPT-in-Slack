"""
AI Agent Tools for RTAI Slack Bot

This module defines tools/functions that the AI agent can call.
"""

import json
import logging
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
    }
]
