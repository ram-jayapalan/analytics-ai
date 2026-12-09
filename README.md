# Analytics AI: Semantic & Ontology-Driven Text-to-SQL Agent

An AI analytics system that translates plain-English business questions into safe, accurate DuckDB SQL using a **Semantic & Ontology Knowledge Graph**, summarizes results into executive narratives with declarative chart specifications, and exposes the entire pipeline over the **Model Context Protocol (MCP)**.

---

## Architecture Overview

```mermaid
flowchart LR
    Client["Client / User\n(MCP Client, CLI, Dashboard)"] <-->|MCP stdio / CLI| Entry["MCP Server / CLI"]
    subgraph Core Pipeline
        Entry --> Graph["1. Semantic & Ontology Graph\n(NetworkX + YAML)"]
        Graph --> SQLGen["2. Constrained SQL Generation\n(LiteLLM + Prompt Context)"]
        SQLGen --> Safety["3. AST Safety Guard\n(SQLGlot Read-Only Check)"]
        Safety --> DB[("4. DuckDB Engine\n(Columnar OLAP)")]
        DB --> Summary["5. Business Insight Summarizer\n(Narrative + Chart Spec)"]
    end
    Summary --> Entry
```

### Why This Architecture?
- **Semantic & Ontology Graph (`NetworkX` + `ontology.yaml`)**: Prevents LLM join hallucinations by computing shortest valid join paths between entities and injecting canonical metric formulas (e.g., `net_revenue`, `average_order_value`).
- **AST-Level SQL Safety (`SQLGlot`)**: Parses generated SQL into a DuckDB Abstract Syntax Tree to enforce read-only `SELECT` / `WITH` queries and block `DROP`, `DELETE`, `UPDATE`, `INSERT`, `ALTER`, and stacked statements.
- **In-Process OLAP (`DuckDB`)**: Fast, zero-server columnar analytical queries over local e-commerce data (`customers`, `products`, `orders`, `order_items`).
- **Declarative Visualization Specs**: Returns structured `ChartRecommendation` metadata (`bar`, `line`, `pie`, `metric_card`, `table`) alongside raw records so any frontend can render interactive charts natively.

---

## Quickstart

### 1. Prerequisites & Installation
Ensure **Python 3.12+** and **[uv](https://docs.astral.sh/uv/)** are installed, then clone the repository and install dependencies:

```bash
# Install uv (if not already installed)
curl -LsSf https://astral.sh/uv/install.sh | sh

# Create virtual environment and install project + dev dependencies
uv sync --extra dev
```

### 2. Environment & Seed Data
```bash
# Copy environment template and optionally add GEMINI_API_KEY or OPENAI_API_KEY
cp .env.example .env

# Seed the local DuckDB database
uv run python -m analytics_ai.data.seed
```
> **Offline / Mock Mode**: If no API key is set (or `OFFLINE_MODE=true`), `LLMClient` automatically uses deterministic mock responses so the entire pipeline and test suite run offline at zero cost.

### 3. Run the Test Suite
```bash
uv run pytest tests/ -v
```

---

## Database Schema & Sample Business Questions

Running `uv run python -m analytics_ai.data.seed` creates a deterministic e-commerce DuckDB database with 4 tables (100 customers, 18 products, 1,000 orders spanning 2023–2024, and associated line items):

```mermaid
erDiagram
    customers ||--o{ orders : "places"
    orders ||--|{ order_items : "contains"
    products ||--o{ order_items : "referenced in"

    customers {
        INTEGER customer_id PK
        VARCHAR first_name
        VARCHAR last_name
        VARCHAR email
        VARCHAR segment "Consumer, Corporate, Small Business"
        VARCHAR region "North America, Europe, Asia Pacific, Latin America"
        DATE signup_date
    }
    products {
        INTEGER product_id PK
        VARCHAR product_name
        VARCHAR category "Electronics, Apparel, Home & Kitchen, Books"
        VARCHAR subcategory "Smartphones, Laptops, Accessories, Footwear, Outerwear, Appliances, Cookware, Technology, Business"
        DECIMAL unit_cost
        DECIMAL unit_price
    }
    orders {
        INTEGER order_id PK
        INTEGER customer_id FK
        DATE order_date "2023-01-01 to 2024-12-31"
        VARCHAR status "completed, cancelled, returned"
        VARCHAR payment_method "credit_card, paypal, bank_transfer"
    }
    order_items {
        INTEGER order_item_id PK
        INTEGER order_id FK
        INTEGER product_id FK
        INTEGER quantity
        DECIMAL unit_price
        DECIMAL discount_pct
    }
```

### Helpful Context for Asking Questions
- **Revenue & Profit**: Revenue metrics (`net_revenue`, `gross_revenue`) and `profit` are calculated from `order_items` (`quantity * unit_price * (1 - discount_pct / 100)`), typically filtered to `orders.status = 'completed'`.
- **Dimensions**: You can slice and group by customer `segment` or `region`, product `category` or `subcategory`, `order_date` (2023–2024), `status`, and `payment_method`.
- **Example Business Questions**:
  - *"What is our total net revenue by product category?"*
  - *"Show me the top 10 customers by total revenue."*
  - *"How does monthly revenue trend across 2023 and 2024?"*
  - *"What is the average order value and order count by customer segment?"*
  - *"Which region has the highest return or cancellation rate?"*
  - *"Compare profit margins across product subcategories."*

---

## Developer CLI Usage

Run [analytics_ai/cli.py](file:///home/rjayapalan/Documents/Projects/analytics-ai/analytics_ai/cli.py) from the terminal:

```bash
# Ask a business question end-to-end (Markdown report)
uv run python -m analytics_ai.cli ask "What is our total revenue by product category?"

# Output raw JSON
uv run python -m analytics_ai.cli ask "What is our total revenue by product category?" --json

# Generate and validate SQL without executing
uv run python -m analytics_ai.cli sql "Show me top customers by revenue"

# Inspect the business ontology
uv run python -m analytics_ai.cli ontology
uv run python -m analytics_ai.cli ontology net_revenue

# Start an interactive REPL
uv run python -m analytics_ai.cli repl
```

---

## MCP Server Usage

Start the MCP server over stdio ([analytics_ai/mcp/server.py](file:///home/rjayapalan/Documents/Projects/analytics-ai/analytics_ai/mcp/server.py)):

```bash
uv run python -m analytics_ai.mcp.server
```

### Exposed MCP Tools
| Tool | Description |
| --- | --- |
| `ask_business_question(question)` | Full end-to-end pipeline: SQL generation, DuckDB execution, executive summary, and chart spec. |
| `inspect_ontology(entity_or_metric?)` | Returns the business glossary, relationships, and metric formulas. |
| `generate_sql_only(question)` | Generates and AST-validates DuckDB SQL without executing it. |
| `execute_analytics_sql(sql)` | Executes a read-only SQL query directly against DuckDB (rejects DDL/DML). |

### Example MCP Client Configuration (Claude Desktop / Cursor)
```json
{
  "mcpServers": {
    "analytics-ai": {
      "command": "/path/to/analytics-ai/.venv/bin/python",
      "args": ["-m", "analytics_ai.mcp.server"],
      "cwd": "/path/to/analytics-ai"
    }
  }
}
```

---

## Frontend Integration Guide

When a dashboard or UI calls `ask_business_question(question)`, it receives a JSON payload containing:
- `data`: Array of record objects (e.g., `[{"category": "Electronics", "net_revenue": 881876.71}, ...]`)
- `columns`: Ordered list of column names
- `insight.summary`: Executive narrative string
- `insight.key_findings`: Bullet-point takeaways
- `insight.chart_recommendation`:
  ```json
  {
    "chart_type": "bar",
    "title": "Net Revenue by Category",
    "x_axis": "category",
    "y_axis": "net_revenue",
    "description": "Bar chart ranking net_revenue across category."
  }
  ```

A frontend charting library (e.g., **Vega-Lite**, **Chart.js**, **Recharts**, or **Plotly**) can map `chart_recommendation` directly:
1. Switch on `chart_recommendation.chart_type` (`bar`, `line`, `pie`, `metric_card`, `table`).
2. Bind `data` as the dataset.
3. Map `chart_recommendation.x_axis` and `chart_recommendation.y_axis` to the chart's X and Y encodings.
4. Render `insight.summary` and `insight.key_findings` alongside the visualization.

---

## Project Structure

```text
analytics_ai/
├── config.py              # Pydantic Settings configuration
├── cli.py                 # Developer CLI (ask, sql, ontology, repl)
├── data/
│   ├── db.py              # DuckDB connection & query helpers
│   └── seed.py            # Synthetic e-commerce data generator
├── semantic/
│   ├── models.py          # Pydantic v2 ontology schemas
│   ├── ontology.yaml      # Declarative entities, joins, metrics, synonyms
│   └── graph.py           # NetworkX shortest-path & term resolver
├── engine/
│   ├── llm.py             # LiteLLM wrapper with offline mock fallback
│   ├── safety.py          # SQLGlot AST read-only validator
│   ├── sql_generator.py   # Context-injected Text-to-SQL generator
│   ├── executor.py        # Safe DuckDB query executor
│   ├── summarizer.py      # Executive insight & chart spec generator
│   └── pipeline.py        # End-to-end AnalyticsPipeline orchestrator
└── mcp/
    └── server.py          # MCPServer exposing 4 analytics tools
```
