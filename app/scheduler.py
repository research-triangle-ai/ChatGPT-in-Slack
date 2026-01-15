"""
Scheduled Jobs for Slack Bot

This module handles scheduled tasks like nightly channel summaries.
"""

import logging
import os
import time
from datetime import datetime
from typing import Optional

from slack_sdk.web import WebClient
from slack_bolt import BoltContext

from app.slack_ops import build_channel_history_as_combined_text
from app.openai_ops import generate_slack_thread_summary
from app.env import OPENAI_TIMEOUT_SECONDS


def post_nightly_summary(
    client: WebClient,
    context: BoltContext,
    channel_id: str,
    logger: logging.Logger,
) -> None:
    """
    Post a nightly summary of yesterday's channel activity.
    Only posts if there were messages in the last day.

    Args:
        client: Slack WebClient instance
        context: Bolt context with OpenAI configuration
        channel_id: The Slack channel ID to summarize
        logger: Logger instance
    """
    try:
        logger.info(f"Running nightly summary for channel {channel_id}")

        # Fetch yesterday's channel history
        channel_content, message_count = build_channel_history_as_combined_text(
            context=context,
            client=client,
            channel=channel_id,
            days=1,  # Only yesterday
        )

        # Skip if no messages
        if message_count == 0:
            logger.info(f"No messages in the last day for channel {channel_id}, skipping summary")
            return

        logger.info(f"Found {message_count} messages in channel {channel_id}, generating summary")

        # Generate summary
        prompt = f"Please summarize the following channel discussion from yesterday ({datetime.now().strftime('%Y-%m-%d')}):\n\n{channel_content}"

        summary = generate_slack_thread_summary(
            context=context,
            logger=logger,
            openai_api_key=context.get("OPENAI_API_KEY"),
            prompt=prompt,
            thread_content="",
            timeout_seconds=OPENAI_TIMEOUT_SECONDS,
        )

        # Post summary to channel
        summary_message = f"📊 *Daily Summary for {datetime.now().strftime('%B %d, %Y')}*\n\n{summary}\n\n_Based on {message_count} messages from yesterday_"

        client.chat_postMessage(
            channel=channel_id,
            text=summary_message,
        )

        logger.info(f"Successfully posted nightly summary to channel {channel_id}")

    except Exception as e:
        logger.error(f"Error generating nightly summary for channel {channel_id}: {e}", exc_info=True)


def schedule_nightly_summaries(
    app,
    channels: list[str],
    summary_time: str = "03:00",
) -> None:
    """
    Schedule nightly summaries for specified channels.

    Args:
        app: Slack Bolt App instance
        channels: List of channel IDs to summarize
        summary_time: Time to run summary in HH:MM format (24-hour, default: "03:00")
    """
    from apscheduler.schedulers.background import BackgroundScheduler
    from apscheduler.triggers.cron import CronTrigger

    logger = logging.getLogger(__name__)

    # Parse time
    hour, minute = summary_time.split(":")

    # Create scheduler
    scheduler = BackgroundScheduler()

    def run_summaries():
        """Run summaries for all configured channels"""
        logger.info("Starting scheduled nightly summaries")

        for channel_id in channels:
            try:
                # Create a context for each channel
                # Note: This is a simplified context. In production, you may need
                # to load installation data for proper authentication
                context = BoltContext()
                context["OPENAI_API_KEY"] = os.environ.get("OPENAI_API_KEY")
                context["OPENAI_MODEL"] = os.environ.get("OPENAI_MODEL", "gpt-3.5-turbo")
                context["OPENAI_TEMPERATURE"] = float(os.environ.get("OPENAI_TEMPERATURE", "1"))
                context["OPENAI_API_TYPE"] = os.environ.get("OPENAI_API_TYPE")
                context["OPENAI_API_BASE"] = os.environ.get("OPENAI_API_BASE")
                context["OPENAI_API_VERSION"] = os.environ.get("OPENAI_API_VERSION")
                context["OPENAI_DEPLOYMENT_ID"] = os.environ.get("OPENAI_DEPLOYMENT_ID")
                context["OPENAI_ORG_ID"] = os.environ.get("OPENAI_ORG_ID")

                # Get client from app
                client = app.client

                post_nightly_summary(
                    client=client,
                    context=context,
                    channel_id=channel_id,
                    logger=logger,
                )

            except Exception as e:
                logger.error(f"Error running summary for channel {channel_id}: {e}", exc_info=True)

    # Schedule the job
    scheduler.add_job(
        run_summaries,
        trigger=CronTrigger(hour=int(hour), minute=int(minute)),
        id='nightly_summary',
        name='Nightly Channel Summary',
        replace_existing=True,
    )

    scheduler.start()
    logger.info(f"Scheduled nightly summaries at {summary_time} for channels: {channels}")

    return scheduler
