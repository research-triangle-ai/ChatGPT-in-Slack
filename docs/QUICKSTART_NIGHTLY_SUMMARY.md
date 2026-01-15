# Quick Start: Nightly Summaries

## 1. Install New Dependency

```bash
pip install apscheduler
```

Or reinstall all requirements:

```bash
pip install -r requirements.txt
```

## 2. Get Your Channel ID

In Slack:
1. Right-click your channel → "View channel details"
2. Scroll down → Click "More"
3. Copy the Channel ID (looks like `C01234ABCDE`)

## 3. Update Your `.env` File

Add these lines:

```bash
# Enable nightly summaries
ENABLE_NIGHTLY_SUMMARIES=true

# Your channel ID (replace with actual ID)
NIGHTLY_SUMMARY_CHANNELS=C01234ABCDE

# Run at 3am (optional, default is 03:00)
NIGHTLY_SUMMARY_TIME=03:00
```

For multiple channels, separate with commas:

```bash
NIGHTLY_SUMMARY_CHANNELS=C01234ABCDE,C56789FGHIJ
```

## 4. Restart Your Bot

```bash
python main.py
```

You should see:

```
INFO:__main__:Enabling nightly summaries for channels: ['C01234ABCDE']
INFO:app.scheduler:Scheduled nightly summaries at 03:00 for channels: ['C01234ABCDE']
```

## 5. Done!

The bot will now:
- ✅ Check for messages every day at 3am
- ✅ Generate a summary if there were discussions
- ✅ Skip posting if the channel was quiet
- ✅ Post the summary to the channel automatically

## Example Summary

```
📊 Daily Summary for January 15, 2026

The team discussed the new API design, with focus on authentication and
rate limiting. John proposed using JWT tokens, which received positive
feedback. Sarah raised concerns about backwards compatibility. The team
agreed to create a migration guide. Next steps: create RFC document.

Based on 23 messages from yesterday
```

## Troubleshooting

**Bot not posting summaries?**
- Make sure `ENABLE_NIGHTLY_SUMMARIES=true` (not `True` or `1`)
- Check channel ID is correct
- Verify bot has permission to post in the channel
- Check logs for errors

**Want to test without waiting until 3am?**
- Temporarily set `NIGHTLY_SUMMARY_TIME=22:30` (for 10:30 PM tonight)
- Or manually trigger via Python (see NIGHTLY_SUMMARIES.md)

Need more help? See [NIGHTLY_SUMMARIES.md](./NIGHTLY_SUMMARIES.md) for full documentation.
