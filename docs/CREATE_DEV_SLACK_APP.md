# Create RTAI Kid Slack App (Dev Bot)

Quick guide to create a second Slack app for development.

## Steps

### 1. Create New Slack App

1. Go to https://api.slack.com/apps
2. Click **"Create New App"** → **"From scratch"**
3. App Name: `RTAI Kid` (or `RTAI Bot Dev`)
4. Pick your workspace
5. Click **"Create App"**

### 2. Configure App

#### Basic Information
1. Go to **"Basic Information"**
2. Under **"Display Information"**:
   - **App name**: `RTAI Kid`
   - **Short description**: Development bot for testing
   - **App icon**: Upload a different icon (so you can tell them apart!)
   - Suggested emoji: 🧒 🔧 🧪 🎮

#### Socket Mode (Required!)
1. Go to **"Socket Mode"** in sidebar
2. Toggle **"Enable Socket Mode"** to ON
3. It will prompt you to create an App-Level Token:
   - Token Name: `socket-token` (or whatever you want)
   - Add scope: `connections:write`
   - Click **"Generate"**
   - **COPY THIS TOKEN** (starts with `xapp-`) → This is your `SLACK_APP_TOKEN`

#### OAuth & Permissions
1. Go to **"OAuth & Permissions"**
2. Scroll to **"Scopes"** → **"Bot Token Scopes"**
3. Add these scopes (same as prod bot):
   ```
   app_mentions:read
   channels:history
   channels:read
   chat:write
   chat:write.public
   files:read
   groups:history
   groups:read
   im:history
   im:read
   im:write
   mpim:history
   mpim:read
   users:read
   ```

4. Scroll up to **"OAuth Tokens for Your Workspace"**
5. Click **"Install to Workspace"**
6. Click **"Allow"**
7. **COPY the Bot User OAuth Token** (starts with `xoxb-`) → This is your `SLACK_BOT_TOKEN`

#### Event Subscriptions
1. Go to **"Event Subscriptions"**
2. Toggle **"Enable Events"** to ON
3. Under **"Subscribe to bot events"**, add:
   ```
   app_mention
   message.channels
   message.groups
   message.im
   message.mpim
   ```
4. Click **"Save Changes"**

### 3. Update Your Local .env

Edit your local `.env` file with the dev bot tokens:

```bash
# RTAI Kid (Dev) - runs on laptop
SLACK_BOT_TOKEN=xoxb-your-dev-bot-token-here
SLACK_APP_TOKEN=xapp-your-dev-app-token-here

OPENAI_API_KEY=sk-your-openai-key

# Optional: Use cheaper model for dev
OPENAI_MODEL=gpt-4o-mini
OPENAI_TEMPERATURE=1.2
```

### 4. Invite Bot to Channels

In Slack, invite the dev bot to your test channels:

```
/invite @RTAI Kid
```

### 5. Run It

```bash
python main.py
```

That's it! Your laptop now runs RTAI Kid (dev), and your remote server runs the prod bot.

## Tips

- **Different Names/Icons**: Use different names and icons so you can easily tell which bot is which in Slack
- **Test Channels**: Create dedicated test channels like `#bot-testing` or `#rtai-dev`
- **Separate API Keys**: Consider using different OpenAI API keys to track dev vs prod usage/costs

## Quick Copy-Paste: Scopes List

For OAuth & Permissions → Bot Token Scopes:

```
app_mentions:read
channels:history
channels:read
chat:write
chat:write.public
files:read
groups:history
groups:read
im:history
im:read
im:write
mpim:history
mpim:read
users:read
```

## Cleanup

You can delete the extra files I created since you don't need them:

```bash
rm .env.dev run_dev.sh run_prod.sh DEV_BOT_SETUP.md
```

Just keep `CREATE_DEV_SLACK_APP.md` (this file) as reference!
