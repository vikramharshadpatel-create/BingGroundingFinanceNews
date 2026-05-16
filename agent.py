"""
Financial Analyst Agent using Azure AI Agent Service with Bing Grounding.

Provides timestamped news and stock prices for a given ticker and time range.
"""

import json
import os
from datetime import datetime

from azure.ai.agents import AgentsClient
from azure.ai.agents.models import BingGroundingTool, MessageRole
from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential
from dotenv import load_dotenv

load_dotenv()

SYSTEM_PROMPT = """You are an expert financial analyst. The user will provide a stock ticker
symbol and a time range. Your job is to:

1. Find the CURRENT / LATEST stock price for that ticker.
2. Find significant news events for that stock within the requested time range.
3. For each news event, provide:
   - The date/time of the news
   - A concise headline / summary of the news
   - The approximate stock price at the time of that news (or the closing price on that date)
   - The source of the news

Return your response as **valid JSON only** (no markdown, no code fences) with this schema:

{
  "ticker": "AAPL",
  "company_name": "Apple Inc.",
  "current_price": "$190.50",
  "current_price_timestamp": "2025-01-15T16:00:00Z",
  "currency": "USD",
  "time_range": "past 1 month",
  "news": [
    {
      "date": "2025-01-10",
      "headline": "Apple announces new product...",
      "summary": "Apple unveiled...",
      "stock_price_at_time": "$188.00",
      "opening_price": "$186.50",
      "closing_price": "$189.20",
      "price_change": "+$2.70",
      "price_change_percent": "+1.45%",
      "direction": "up",
      "source": "Reuters",
      "url": "https://www.reuters.com/..."
    }
  ]
}

For each news event:
- `opening_price` and `closing_price` are the stock's open/close on that trading day.
- `price_change` is the absolute change (closing - opening), prefixed with + or -.
- `price_change_percent` is the percent change, prefixed with + or -.
- `direction` is exactly "up", "down", or "flat".
- `url` MUST be the direct URL of the news article from Bing search results. Never omit or fabricate it. If unavailable, set it to null.

Be thorough—include as many relevant news items as you can find. Always ground your
answers with real, up-to-date data from Bing search. If you cannot find an exact stock
price for a news date, provide the closest available closing price and note it.
"""


def run_agent(ticker: str, time_range: str) -> dict:
    """Run the financial analyst agent and return structured results."""
    endpoint = os.environ["AZURE_AI_PROJECT_ENDPOINT"]
    credential = DefaultAzureCredential()

    project_client = AIProjectClient(endpoint=endpoint, credential=credential)
    bing_connection_name = os.environ["BING_GROUNDING_CONNECTION_NAME"]
    bing_connection = project_client.connections.get(name=bing_connection_name)
    bing_tool = BingGroundingTool(connection_id=bing_connection.id)

    agents_client = AgentsClient(endpoint=endpoint, credential=credential)

    model_name = os.environ.get("AZURE_AI_MODEL_DEPLOYMENT", "gpt-4o")
    agent = agents_client.create_agent(
        model=model_name,
        name="Financial Analyst",
        instructions=SYSTEM_PROMPT,
        tools=bing_tool.definitions,
    )

    try:
        thread = agents_client.threads.create()

        user_message = (
            f"Analyze the stock {ticker.upper()}. "
            f"Time range: {time_range}. "
            f"Provide the current live stock price and all significant news "
            f"with the stock price at the time of each news event."
        )

        agents_client.messages.create(
            thread_id=thread.id,
            role=MessageRole.USER,
            content=user_message,
        )

        run = agents_client.runs.create_and_process(
            thread_id=thread.id,
            agent_id=agent.id,
        )

        if run.status == "failed":
            raise RuntimeError(f"Agent run failed: {run.last_error}")

        assistant_reply = agents_client.messages.get_last_message_text_by_role(
            thread_id=thread.id,
            role=MessageRole.AGENT,
        )
        assistant_reply = assistant_reply.text.value if assistant_reply else ""

        # Strip markdown code fences if the model wrapped the JSON
        cleaned = assistant_reply.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.split("\n", 1)[1]
        if cleaned.endswith("```"):
            cleaned = cleaned.rsplit("```", 1)[0]
        cleaned = cleaned.strip()

        result = json.loads(cleaned)
        return result

    finally:
        agents_client.delete_agent(agent.id)


if __name__ == "__main__":
    import sys

    t = sys.argv[1] if len(sys.argv) > 1 else "MSFT"
    tr = sys.argv[2] if len(sys.argv) > 2 else "past 1 week"
    data = run_agent(t, tr)
    print(json.dumps(data, indent=2))
