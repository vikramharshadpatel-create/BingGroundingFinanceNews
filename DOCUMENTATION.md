# Code Documentation — Financial News Analyst Agent

This document provides a detailed explanation of every module, class, and function in the project.

---

## Table of Contents

1. [agent.py — Core Agent Logic](#agentpy--core-agent-logic)
2. [app.py — Flask Web Server](#apppy--flask-web-server)
3. [templates/index.html — Frontend UI](#templatesindexhtml--frontend-ui)

---

## `agent.py` — Core Agent Logic

This module contains the AI agent that communicates with Azure AI Agent Service using Bing Grounding to fetch real-time stock data and news.

### Constants

#### `SYSTEM_PROMPT`

A multi-line string that instructs the AI model on its role and expected output format. Key responsibilities defined in the prompt:

- Retrieve the **current/latest stock price** for a given ticker.
- Find **significant news events** within the requested time range.
- For each news event, include the date, headline, summary, stock price at that time, **opening and closing prices**, **absolute and percent price change**, **direction (up / down / flat)**, source, and the **direct URL** of the news article.
- Return results as **strict JSON** conforming to the predefined schema below.

**JSON schema returned to the caller:**

```json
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
      "headline": "...",
      "summary": "...",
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
```

### Functions

#### `run_agent(ticker: str, time_range: str) -> dict`

The main orchestration function that creates an AI agent, sends a query, and returns structured financial data.

**Parameters:**

| Parameter | Type | Description |
|---|---|---|
| `ticker` | `str` | Stock ticker symbol (e.g., `"MSFT"`, `"AAPL"`). |
| `time_range` | `str` | Human-readable time range (e.g., `"past 1 week"`, `"past 3 months"`). |

**Environment variables read:**

| Variable | Required | Description |
|---|---|---|
| `AZURE_AI_PROJECT_ENDPOINT` | Yes | Azure AI Foundry project endpoint URL. |
| `BING_GROUNDING_CONNECTION_NAME` | Yes | Name of the Bing Search connection in the project's connected resources. |
| `AZURE_AI_MODEL_DEPLOYMENT` | No | Model deployment name in Foundry. Defaults to `gpt-4o`. |

**Execution Flow:**

1. **Build clients** — Constructs an `AIProjectClient` (for resolving the Bing connection) and an `AgentsClient` (for agent / thread / message / run operations), both authenticated via `DefaultAzureCredential` against the project endpoint.
2. **Set up Bing Grounding** — Looks up the Bing connection by name via `project_client.connections.get(name=...)`, then wraps its `id` in a `BingGroundingTool`.
3. **Create agent** — Creates a temporary AI agent using the deployment name from `AZURE_AI_MODEL_DEPLOYMENT` (or `gpt-4o`) with the `SYSTEM_PROMPT` instructions and Bing Grounding tool attached.
4. **Create thread & message** — Calls `agents_client.threads.create()` and `agents_client.messages.create(...)` to open a conversation and post the user prompt requesting analysis of the ticker and time range.
5. **Run agent** — Calls `agents_client.runs.create_and_process(...)` which dispatches the message, lets the model invoke Bing Grounding as needed, and waits for completion.
6. **Extract response** — Uses `agents_client.messages.get_last_message_text_by_role(role=MessageRole.AGENT)` to retrieve the assistant’s reply text.
7. **Parse JSON** — Strips any accidental markdown code fences (```` ``` ````) and parses the cleaned string into a Python `dict`.
8. **Cleanup** — In a `finally` block, deletes the temporary agent to avoid resource leaks.

**Returns:** A `dict` matching the JSON schema above.

**Raises:** `RuntimeError` if the agent run fails; `json.JSONDecodeError` if the response cannot be parsed.

#### `__main__` Block

Allows running the agent directly from the command line:

```bash
python agent.py AAPL "past 2 weeks"
```

Defaults to `MSFT` and `"past 1 week"` if no arguments are provided. Prints the result as formatted JSON to stdout.

### Key Azure SDK Classes Used

| Class | Package | Purpose |
|---|---|---|
| `AIProjectClient` | `azure.ai.projects` | Project-level client used here to resolve the Bing Grounding connection by name. |
| `AgentsClient` | `azure.ai.agents` | Client for agent / thread / message / run operations against the project endpoint. |
| `BingGroundingTool` | `azure.ai.agents.models` | Wraps a Bing Search connection into a tool definition that can be attached to an agent, allowing the model to perform live web searches. |
| `MessageRole` | `azure.ai.agents.models` | Enum for message roles (`USER`, `AGENT`) used to create and filter conversation messages. |
| `DefaultAzureCredential` | `azure.identity` | Provides a credential chain that automatically selects the best available authentication method (CLI, managed identity, environment, etc.). |

---

## `app.py` — Flask Web Server

A lightweight Flask application that serves the HTML frontend and exposes a REST API for the agent.

### Application Instance

#### `app = Flask(__name__)`

Creates the Flask application instance. Uses the default `templates/` directory for Jinja2 HTML templates.

### Routes

#### `GET /` → `index()`

Serves the main HTML page (`templates/index.html`). This is the single-page application that users interact with in their browser.

#### `POST /analyze` → `analyze()`

The API endpoint that the frontend calls to trigger a stock analysis.

**Request Body (JSON):**

| Field | Type | Required | Description |
|---|---|---|---|
| `ticker` | `string` | Yes | Stock ticker symbol. |
| `time_range` | `string` | No | Time range for news lookup. Defaults to `"past 1 month"`. |

**Response:**

- **200 OK** — Returns the agent's JSON result directly (ticker, company name, current price, news array with per-event open/close/change and article URL).
- **400 Bad Request** — Returned when the ticker is empty. Body: `{"error": "Ticker symbol is required"}`.
- **500 Internal Server Error** — Returned when the agent encounters an error. Body: `{"error": "<error message>"}`.

**Logic:**
1. Parses the JSON request body.
2. Validates that `ticker` is non-empty.
3. Calls `run_agent(ticker, time_range)` from `agent.py`.
4. Returns the result as JSON or an error response.

#### `__main__` Block

Starts the Flask development server on **port 5050** with debug mode enabled:

```bash
python app.py
```

---

## `templates/index.html` — Frontend UI

A self-contained single-page application with embedded CSS and JavaScript. No external dependencies or build tools required.

### CSS Design System

Uses CSS custom properties (`:root` variables) for a consistent **dark theme**:

| Variable | Value | Usage |
|---|---|---|
| `--bg` | `#0f1117` | Page background |
| `--surface` | `#1a1d27` | Card / component backgrounds |
| `--border` | `#2a2d3a` | Borders and dividers |
| `--text` | `#e4e6ed` | Primary text color |
| `--muted` | `#8b8fa3` | Secondary / subtle text |
| `--accent` | `#4f8ff7` | Interactive elements, highlights |
| `--green` | `#34d399` | Positive indicators (stock price) |
| `--red` | `#f87171` | Error states |

### HTML Structure

| Element | ID | Purpose |
|---|---|---|
| Search form | `searchForm` | Contains ticker input, time range dropdown, and analyze button. |
| Error message | `errorMsg` | Hidden `div` that displays API errors. |
| Loader | `loader` | Animated spinner shown during agent processing. |
| Results container | `results` | Wraps the price header and news timeline; hidden until data arrives. |
| Price header | `priceHeader` | Displays ticker symbol, company name, and current live price. |
| Timeline | `timeline` | Vertical timeline of news items with a CSS `::before` connector line. |

### JavaScript Functions

#### `form.addEventListener('submit', ...)` — Form Submit Handler

Handles the analyze form submission:

1. Prevents default form submit behavior.
2. Extracts and uppercases the ticker value.
3. Shows the loading spinner, hides previous results/errors.
4. Sends a `POST` request to `/analyze` with the ticker and time range as JSON.
5. On success, calls `renderResults()` to display the data.
6. On failure, shows the error message.
7. Always re-enables the submit button and hides the spinner.

#### `renderResults(data)` — Render Agent Response

Takes the JSON response from the API and builds the HTML output:

1. **Price header** — Populates the ticker symbol, company name, currency, time range, current price, and timestamp.
2. **News timeline** — Iterates over the `news` array and creates a `.news-item` card for each entry showing:
   - Date and stock price at the time of the event.
   - Headline and summary.
   - A **price-movement row** with the day’s **opening price**, **closing price**, and **absolute / percent change** badge. The badge is color-coded green (▲ up), red (▼ down), or neutral (flat) based on the `direction` field.
   - The **source name** plus a “Read article ↗” link pointing at the article `url` (opens in a new tab with `rel="noopener noreferrer"`).

   If the news array is empty, displays a “No news found” message.

#### `escapeHtml(str)` — HTML Escaping Utility

Prevents XSS attacks by using the DOM's built-in text content escaping. Creates a temporary `div` element, sets its `textContent` to the input string, then reads back the safely escaped `innerHTML`.
