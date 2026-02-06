# Nightly Channel Summaries

This feature automatically posts a daily summary of channel activity at a scheduled time (default: 3:00 AM).

## How It Works

1. **Scheduled**: Runs every day at the configured time (default 3:00 AM)
2. **Smart**: Only posts if there were messages in the last 24 hours
3. **AI-Powered**: Uses OpenAI to generate concise summaries of discussions
4. **Multi-Channel**: Can summarize multiple channels

## Setup Instructions

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

This will install APScheduler, which is required for scheduling.

### 2. Configure Environment Variables

Add these to your `.env` file:

```bash
# Enable nightly summaries
ENABLE_NIGHTLY_SUMMARIES=true

# Channel IDs to summarize (comma-separated)
# To get channel IDs: Right-click channel in Slack → View channel details → Copy channel ID
NIGHTLY_SUMMARY_CHANNELS=C01234ABCDE,C56789FGHIJ

# Time to run summaries (24-hour format, default: 03:00)
NIGHTLY_SUMMARY_TIME=03:00
```

### 3. Get Channel IDs

To find your Slack channel IDs:

1. Open Slack
2. Right-click on the channel name
3. Select "View channel details"
4. Scroll down and click "More" at the bottom
5. Copy the Channel ID (starts with `C`)

### 4. Test It

You can test the summary function manually:

```python
from app.scheduler import post_nightly_summary
from slack_sdk.web import WebClient
from slack_bolt import BoltContext
import logging
import os

# Setup
client = WebClient(token=os.environ["SLACK_BOT_TOKEN"])
context = BoltContext()
context["OPENAI_API_KEY"] = os.environ["OPENAI_API_KEY"]
context["OPENAI_MODEL"] = os.environ.get("OPENAI_MODEL", "gpt-4o")
# ... add other context vars

logger = logging.getLogger(__name__)

# Run summary for a channel
post_nightly_summary(
    client=client,
    context=context,
    channel_id="C01234ABCDE",  # Your channel ID
    logger=logger,
)
```

### 5. Start the Bot

```bash
python main.py
```

You should see logs indicating the scheduler is running:

```
INFO:__main__:Enabling nightly summaries for channels: ['C01234ABCDE', 'C56789FGHIJ']
INFO:app.scheduler:Scheduled nightly summaries at 03:00 for channels: ['C01234ABCDE', 'C56789FGHIJ']
```

## How Summaries Look

When posted, summaries appear like this:

```
📊 Daily Summary for January 15, 2026

[AI-generated summary of yesterday's discussions]

Based on 42 messages from yesterday
```

## Configuration Options

### `ENABLE_NIGHTLY_SUMMARIES`
- **Type**: Boolean (`true` or `false`)
- **Default**: `false`
- **Description**: Master switch to enable/disable nightly summaries

### `NIGHTLY_SUMMARY_CHANNELS`
- **Type**: Comma-separated channel IDs
- **Default**: Empty
- **Example**: `C01234ABCDE,C56789FGHIJ,C99999ZZZZZ`
- **Description**: List of channels to summarize nightly

### `NIGHTLY_SUMMARY_TIME`
- **Type**: Time in HH:MM format (24-hour)
- **Default**: `03:00`
- **Examples**: `03:00` (3 AM), `22:30` (10:30 PM)
- **Description**: When to run the summaries

## Customization

### Change Summary Format

Edit `app/scheduler.py`, function `post_nightly_summary`:

```python
# Customize the summary message format
summary_message = f"📊 *Daily Summary for {datetime.now().strftime('%B %d, %Y')}*\n\n{summary}\n\n_Based on {message_count} messages from yesterday_"
```

### Change Time Window

By default, it summarizes the last 24 hours. To change:

```python
# In post_nightly_summary function
channel_content, message_count = build_channel_history_as_combined_text(
    context=context,
    client=client,
    channel=channel_id,
    days=1,  # Change this number (1 = yesterday, 2 = last 2 days, etc.)
)
```

### Change Model

Use a different OpenAI model in your `.env`:

```bash
# Use a faster/cheaper model for summaries
OPENAI_MODEL=gpt-4o-mini

# Or use GPT-5.2-mini
OPENAI_MODEL=gpt-5.2-mini
```

## Troubleshooting

### Summaries Not Posting

1. Check logs for errors
2. Verify `ENABLE_NIGHTLY_SUMMARIES=true`
3. Verify channel IDs are correct
4. Check that the bot has permission to post in those channels
5. Ensure OpenAI API key is valid

### Wrong Time

- Make sure time is in 24-hour format: `03:00` not `3:00 AM`
- Time is based on server's timezone
- Check server timezone: `date` (Linux/Mac) or `tzutil /g` (Windows)

### No Messages but Summary Still Posts

This shouldn't happen - the code checks `message_count == 0` and skips posting. If it does happen, check the logs.

## Production Deployment (AWS Lambda)

For production deployment on AWS Lambda, you'll need to use **AWS EventBridge** (CloudWatch Events) instead of APScheduler:

1. Create a separate Lambda function for the nightly summary
2. Use EventBridge to trigger it on a schedule (cron expression)
3. The Lambda function should call `post_nightly_summary` for each channel

Example EventBridge cron: `cron(0 3 * * ? *)` (3:00 AM UTC daily)

## Security Notes

- Bot needs `channels:history` permission to read messages
- Bot needs `chat:write` permission to post summaries
- Never commit your `.env` file with real tokens/keys
- Use environment-specific configuration for dev/staging/prod
