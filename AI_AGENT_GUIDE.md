# AI Agent Development Guide

This Slack bot is being developed as an **AI Agent** that can use tools to accomplish tasks. This is a fun learning project for building agentic AI systems!

## Current Architecture

The bot uses **OpenAI Function Calling** to give the AI agent access to tools it can call when needed.

### How It Works

1. User sends a message to the bot
2. Message is sent to OpenAI along with available tool definitions
3. OpenAI decides whether to:
   - Respond directly with text
   - Call a tool to get information first
4. If a tool is called:
   - The tool function executes
   - Results are sent back to OpenAI
   - OpenAI generates a final response using the tool results
5. Response is posted to Slack

## Current Tools

### 1. Channel Summarization (`summarize_channel`)

**File:** `app/agent_tools.py`

Allows the AI to summarize channel messages from the last X days.

**Usage examples:**
- "Can you summarize the last week?"
- "What happened in the last 14 days?"
- "Give me a tldr"
- "Catch me up"

### 2. AI News from Hacker News (`get_top_news`)

**File:** `app/agent_tools.py`

Fetches top AI-related news from Hacker News using their Algolia search API. Returns high-quality, community-curated tech news.

**Setup Required:**
- None! The Hacker News API requires no authentication.

**Usage examples:**
- "What's the latest AI news?"
- "Show me tech news"
- "Give me AI headlines"
- "What's happening in machine learning?"
- "Show me 10 AI articles from Hacker News"

**Returns:**
- Article title and URL
- Points (upvotes)
- Author
- Number of comments
- Link to Hacker News discussion

## Adding New Tools

### Step 1: Define the Tool Function

Add a new function to `app/agent_tools.py`:

```python
def your_new_tool(param1: str, param2: int = 10) -> str:
    """
    Description of what this tool does.

    Args:
        param1: Description of param1
        param2: Description of param2 (default: 10)

    Returns:
        JSON string with results
    """
    try:
        # Your tool logic here
        # You can access:
        # - _current_context (BoltContext)
        # - _current_client (WebClient)
        # - _current_logger (Logger)

        result = {"success": True, "data": "..."}
        return json.dumps(result)

    except Exception as e:
        return json.dumps({"error": str(e), "success": False})
```

### Step 2: Add OpenAI Function Definition

Add the function definition to the `functions` list in `app/agent_tools.py`:

```python
functions = [
    # ... existing tools ...
    {
        "name": "your_new_tool",
        "description": "Clear description of when to use this tool. The AI reads this to decide when to call it.",
        "parameters": {
            "type": "object",
            "properties": {
                "param1": {
                    "type": "string",
                    "description": "What this parameter is for"
                },
                "param2": {
                    "type": "integer",
                    "description": "What this parameter is for",
                    "default": 10,
                    "minimum": 1,
                    "maximum": 100
                }
            },
            "required": ["param1"]  # List required params
        }
    }
]
```

### Step 3: Update System Prompt (Optional)

If you want to explicitly tell the AI about the new tool, update the system prompt in `.env`:

```
OPENAI_SYSTEM_TEXT="You are an AI agent assistant...

You have access to tools:
- summarize_channel: For summaries and recaps
- your_new_tool: For doing X when users ask about Y
..."
```

### Step 4: Test It!

Restart the bot and try asking the AI to use your tool:

```
@Bot can you do X?
```

The AI should automatically detect when to use your tool based on the description you provided!

## Tool Ideas to Implement

Here are some fun tools you could add:

1. **Search Messages** - Search for keywords in channel history
2. **User Stats** - Get stats about a user's activity
3. **Schedule Meeting** - Create calendar events (would need calendar API)
4. **Fetch URL** - Get content from a URL and summarize it
5. **Code Search** - Search a GitHub repo
6. **Weather** - Get weather for a location
7. **Define Term** - Look up definitions or acronyms
8. **Sentiment Analysis** - Analyze mood/sentiment of recent messages
9. **Remind Me** - Set reminders (would need persistence)
10. **Poll Create** - Create a quick poll

## Best Practices

1. **Keep tools focused** - Each tool should do one thing well
2. **Return JSON** - Always return JSON-formatted strings
3. **Handle errors gracefully** - Catch exceptions and return error objects
4. **Good descriptions** - The AI relies on descriptions to know when to use tools
5. **Validate inputs** - Check and sanitize parameters
6. **Use type hints** - Makes code clearer and helps with debugging

## Architecture Notes

### Why Global Context?

The `_current_context`, `_current_client`, and `_current_logger` globals are a workaround because OpenAI function calls need to be stateless functions. We set these at the start of each conversation so tools can access Slack APIs.

### Alternative: Dependency Injection

For a more robust solution, you could:
1. Create a wrapper class that holds context
2. Use closures to inject context into tool functions
3. This avoids global state but is more complex

For this fun project, globals work fine! 🎉

## Learning Resources

- [OpenAI Function Calling Guide](https://platform.openai.com/docs/guides/function-calling)
- [Building AI Agents](https://www.anthropic.com/research/building-effective-agents)
- [Slack Bolt Python](https://slack.dev/bolt-python/)

## Next Steps

Try adding a new tool! Start with something simple like:
- A tool that tells you the current time
- A tool that counts messages from a specific user
- A tool that generates a random dad joke

Have fun building your AI agent! 🤖✨
