# 📈 Financial News Analyst Agent

An AI-powered financial analyst that uses **Azure AI Agent Service** with **Bing Grounding** to provide real-time stock prices and timestamped news for any stock ticker.

## Features

- 🔍 Live stock price lookup via Bing Grounding
- 📰 Timestamped news timeline with stock price at the time of each event
- 📈 Per-event opening price, closing price, and absolute / percent price change with up/down indicator
- 🔗 Direct links to source news articles (URLs returned by Bing)
- 🌐 Clean HTML web interface with dark theme
- ⚡ Powered by Azure AI Agent Service (GPT-4o + Bing Search)

## Prerequisites

1. **Azure AI Foundry project** with a deployed GPT-4o model
2. **Bing Grounding connection** configured in your AI Foundry project
   - In Azure AI Foundry → your project → **Connected resources** → add a **Bing Search** connection
3. **Azure CLI** authenticated (`az login`)

## Setup

```bash
cd C:\src\FinanceNewsAiAgent

# Create and activate virtual environment
python -m venv .venv
.venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
copy .env.example .env
# Edit .env with your connection string and Bing connection name
```

## Finding Your Configuration Values

### Project Endpoint (`AZURE_AI_PROJECT_ENDPOINT`)
Azure AI Foundry → Your Project → **Overview** → **Endpoint**
(Format: `https://<resource>.services.ai.azure.com/api/projects/<project>`)

### Bing Grounding Connection Name (`BING_GROUNDING_CONNECTION_NAME`)
Azure AI Foundry → Your Project → **Connected resources** → Name of your Bing Search connection

### Model Deployment Name (`AZURE_AI_MODEL_DEPLOYMENT`)
Azure AI Foundry → Your Project → **Models + endpoints** → Name of your deployed GPT-4o model
(This is the **deployment name**, not the model family. Defaults to `gpt-4o`.)

## Usage

### Web Interface
```bash
python app.py
```
Open http://localhost:5050, enter a ticker (e.g., `MSFT`) and select a time range.

### Command Line
```bash
python agent.py AAPL "past 2 weeks"
```

## How It Works

1. User submits a stock ticker and time range
2. An Azure AI Agent is created with Bing Grounding tool enabled
3. The agent searches Bing for current stock price and recent news
4. Results are returned as structured JSON and rendered in an HTML timeline
5. The agent is cleaned up after each request
