## Status: ✅ Completed & Verified

### Completed Deliverables:
1. **Virtual Environment & Dependencies**: Initialized with `uv` (`pyproject.toml`).
2. **Environment Configuration**: [config.py](file:///home/rjayapalan/Documents/Projects/analytics-ai/analytics_ai/config.py) using Pydantic Settings.
3. **DuckDB Engine**: [db.py](file:///home/rjayapalan/Documents/Projects/analytics-ai/analytics_ai/data/db.py) with connection helpers, cursor context manager, and query execution.
4. **Data Seed**: [seed.py](file:///home/rjayapalan/Documents/Projects/analytics-ai/analytics_ai/data/seed.py) populating 100 customers, 18 products, 1,000 orders, and 2,545 order items with realistic foreign key relationships and status values.
5. **Automated Tests**: [test_db_seed.py](file:///home/rjayapalan/Documents/Projects/analytics-ai/tests/test_db_seed.py) passing all 3 tests (table creation, relational integrity check, and analytical multi-table aggregation).

---

# Implementation Plan: Milestone 1 — Environment Setup, Scaffolding & DuckDB Data Engine

## Goal Description
Establish the foundational data and runtime layer for our AI analytics agent. This milestone sets up the Python 3.12+ environment with `uv`, defines project dependencies, configures project settings/secrets handling, seeds a local DuckDB analytical database with an e-commerce schema, and verifies data integrity with automated `pytest` tests.

---

## Learning Context: Why These Choices?

### 1. Why `uv` for Python Project & Dependency Management?
- `uv` is an extremely fast, modern Python package installer and resolver written in Rust.
- It unifies virtual environment creation, package locking (`uv.lock`), and execution (`uv run pytest`) into one clean workflow without polluting your global Python installation.

### 2. Why DuckDB as our Analytical Engine (OLAP vs OLTP)?
- Traditional databases (Postgres, MySQL, SQLite) are **OLTP** (Row-Oriented): optimized for inserting/updating single rows quickly (e.g., adding an item to a shopping cart).
- DuckDB is **OLAP** (Column-Oriented): it stores and processes data by column.
- In analytics, queries look like: `SELECT category, SUM(quantity * unit_price) FROM ... GROUP BY category`. A columnar engine only reads the columns needed (`category`, `quantity`, `unit_price`), ignoring other columns. It runs in-process (zero server daemon to run), vectorized, and handles millions of rows in milliseconds on a laptop.

### 3. The E-Commerce Data Model
We will create 4 tables that mirror real-world business structures:
- `customers` (Dimension): Customer demographics, segment, region, signup date.
- `products` (Dimension): Product catalog, category, cost, and price.
- `orders` (Fact / Header): Order date, customer foreign key, and order status (`completed`, `cancelled`, `returned`).
- `order_items` (Fact / Line item): Granular items per order, product foreign key, quantity, unit price, and discount percentage.

---

## User Review Required

> [!NOTE]
> All code will run in a local virtual environment managed by `uv`. The database file will be saved at `data/analytics.duckdb` (and added to `.gitignore` so large binary database files aren't checked into git).

---

## Proposed Changes

### Component: Project Configuration & Packaging
Initialize modern Python packaging metadata and environment configuration.

#### [NEW] [pyproject.toml](file:///home/rjayapalan/Documents/Projects/analytics-ai/pyproject.toml)
Defines project dependencies:
- `mcp[cli]>=1.0.0`
- `duckdb>=1.1.0`
- `pydantic>=2.0.0`
- `pydantic-settings>=2.0.0`
- `networkx>=3.0`
- `pyyaml>=6.0`
- `sqlglot>=25.0.0`
- `google-genai>=1.0.0`
- `litellm>=1.40.0`
- `pytest>=8.0.0` (dev dependency)

#### [NEW] [.env.example](file:///home/rjayapalan/Documents/Projects/analytics-ai/.env.example)
Template containing configurable environment variables:
- `DUCKDB_PATH=data/analytics.duckdb`
- `LOG_LEVEL=INFO`
- `GEMINI_API_KEY=`
- `OPENAI_API_KEY=`

#### [MODIFY] [.gitignore](file:///home/rjayapalan/Documents/Projects/analytics-ai/.gitignore)
Add `.venv/`, `__pycache__/`, `*.duckdb`, `.env` to ignore lists.

---

### Component: Application Config & Core Database Module
Manage settings and provide connection pooling / execution helpers for DuckDB.

#### [NEW] [analytics_ai/config.py](file:///home/rjayapalan/Documents/Projects/analytics-ai/analytics_ai/config.py)
A Pydantic `BaseSettings` class loading configuration from environment and `.env`.

#### [NEW] [analytics_ai/data/db.py](file:///home/rjayapalan/Documents/Projects/analytics-ai/analytics_ai/data/db.py)
Database connection helper providing:
- Thread-safe connection handling to DuckDB.
- `execute_query(sql: str) -> tuple[list[str], list[tuple]]`: Returns column names and result rows.
- Helper to inspect schema / tables.

#### [NEW] [analytics_ai/data/seed.py](file:///home/rjayapalan/Documents/Projects/analytics-ai/analytics_ai/data/seed.py)
Seed data generator:
- Creates `customers`, `products`, `orders`, `order_items` tables.
- Seeds deterministic, realistic data across 2023–2024 (e.g. 100 customers, 50 products, 1,000 orders, 2,500 order items).
- Prints summary statistics when run directly (`uv run python -m analytics_ai.data.seed`).

---

### Component: Automated Tests

#### [NEW] [tests/test_db_seed.py](file:///home/rjayapalan/Documents/Projects/analytics-ai/tests/test_db_seed.py)
Pytest suite that:
1. Tests database connection and initialization on a test database.
2. Asserts all 4 tables exist.
3. Asserts row counts are greater than 0 and foreign key references are consistent.
4. Asserts basic aggregation queries (e.g. total revenue) work without error.

---

## Verification Plan

### Automated Tests
```bash
uv run pytest tests/test_db_seed.py -v
```

### Manual Verification
1. Run the seed script:
   ```bash
   uv run python -m analytics_ai.data.seed
   ```
2. Verify table creation and sample queries via a one-line DuckDB query check:
   ```bash
   uv run python -c "from analytics_ai.data.db import get_db; conn = get_db(); print(conn.execute('SELECT count(*) FROM orders').fetchall())"
   ```
3. Update [PLAN.md](file:///home/rjayapalan/Documents/Projects/analytics-ai/PLAN.md) checklist for Milestone 1.
4. Draft Post #2 in `social-media.txt` covering Milestone 1 learnings and insights.
## Status: ✅ Completed & Verified

### Completed Deliverables:
1. **Semantic Layer Models**: [models.py](file:///home/rjayapalan/Documents/Projects/analytics-ai/analytics_ai/semantic/models.py) defining strict Pydantic v2 schemas (`Entity`, `Attribute`, `Metric`, `Relationship`, `OntologyDefinition`).
2. **Declarative Business Ontology**: [ontology.yaml](file:///home/rjayapalan/Documents/Projects/analytics-ai/analytics_ai/semantic/ontology.yaml) declaring business metrics (`net_revenue`, `gross_revenue`, `average_order_value`, `order_count`), join relationships, and business synonym dictionaries.
3. **NetworkX Graph Engine**: [graph.py](file:///home/rjayapalan/Documents/Projects/analytics-ai/analytics_ai/semantic/graph.py) implementing shortest-path join path resolution, entity/metric term mapping from natural language, and minimal prompt context generation.
4. **Automated Tests**: [test_semantic_graph.py](file:///home/rjayapalan/Documents/Projects/analytics-ai/tests/test_semantic_graph.py) passing all 6 tests (ontology loading, graph connectivity, direct/multi-hop join paths, synonym resolution, prompt context).

---

# Implementation Plan: Milestone 2 — Semantic Layer & Business Ontology Graph

## Goal Description
Build an in-memory Semantic Layer & Business Ontology Graph using **Pydantic v2**, **PyYAML**, and **NetworkX**. This layer acts as the single source of business truth between unstructured natural language user questions and the underlying physical database schema.

---

## Learning Context: Why Do We Need a Semantic & Ontology Graph?

As a seasoned data engineer, you know that in real analytics:
1. **Raw schemas are dumb**: A database table only knows column names and types (`unit_price DECIMAL(10,2)`). It does not know that "Revenue" requires subtracting `discount_pct`, or that "Active Customers" must exclude cancelled accounts.
2. **The "Join Trap" (Fan-out / Chasm traps)**: If an LLM is asked *"What were customer sales by region?"*, an LLM without guidance might try to join `customers` directly to `products` or join through unrelated tables. 
3. **Synonym & Metric Ambiguity**: Business users ask for *"Turnover"*, *"GMV"*, *"Sales"*, or *"Top buyers"*. Without a semantic layer, the LLM hallucinates column names or invents inconsistent formulas.

### How NetworkX Solves This:
We model our database entities as a graph:
- **Nodes**: Entities (`Customer`, `Order`, `Product`, `OrderItem`).
- **Edges**: Valid relational joins with explicit ON-clauses and cardinalities:
  - `Customer` ──(1:N)──> `Order` (`orders.customer_id = customers.customer_id`)
  - `Order` ──(1:N)──> `OrderItem` (`order_items.order_id = orders.order_id`)
  - `OrderItem` ──(N:1)──> `Product` (`order_items.product_id = products.product_id`)

When a user asks a question mentioning `customers` and `products`, the `SemanticGraph` uses NetworkX's **Dijkstra's shortest path** or simple path algorithm to compute the exact sequence of joins needed:
`customers -> orders -> order_items -> products`. The LLM is given this deterministic path, preventing join hallucination completely.

```mermaid
graph LR
    C[customers] -->|customer_id| O[orders]
    O -->|order_id| OI[order_items]
    OI -->|product_id| P[products]

    subgraph Metrics
        M1["gross_revenue = SUM(quantity * unit_price)"]
        M2["net_revenue = SUM(quantity * unit_price * (1 - discount_pct))"]
        M3["average_order_value = net_revenue / COUNT(DISTINCT order_id)"]
    end
```

---

## User Review Required

> [!NOTE]
> The ontology will be authored in a clean, human-readable YAML file ([analytics_ai/semantic/ontology.yaml](file:///home/rjayapalan/Documents/Projects/analytics-ai/analytics_ai/semantic/ontology.yaml)). Any data engineer can update metrics, add synonyms, or register new tables without modifying Python code.

---

## Proposed Changes

### Component: Semantic Models (`analytics_ai/semantic/models.py`)
Pydantic v2 schemas for strict typing, schema validation, and serialization.

#### [NEW] [analytics_ai/semantic/models.py](file:///home/rjayapalan/Documents/Projects/analytics-ai/analytics_ai/semantic/models.py)
- `Attribute`: Column name, data type, description, primary_key flag.
- `Entity`: Entity name, physical table name, description, list of attributes.
- `Metric`: Metric name, canonical SQL formula, required tables, default filters (e.g. `orders.status = 'completed'`), description, synonyms.
- `Relationship`: Source entity, target entity, join_type (`INNER`, `LEFT`), join_condition.
- `OntologyDefinition`: Root model holding entities, relationships, metrics, and global synonyms.

---

### Component: Declarative Business Ontology (`analytics_ai/semantic/ontology.yaml`)

#### [NEW] [analytics_ai/semantic/ontology.yaml](file:///home/rjayapalan/Documents/Projects/analytics-ai/analytics_ai/semantic/ontology.yaml)
Defines:
- **Entities**: `customers`, `products`, `orders`, `order_items`.
- **Relationships**:
  - `orders` -> `customers` on `orders.customer_id = customers.customer_id`
  - `order_items` -> `orders` on `order_items.order_id = orders.order_id`
  - `order_items` -> `products` on `order_items.product_id = products.product_id`
- **Metrics**:
  - `gross_revenue`: `SUM(order_items.quantity * order_items.unit_price)`
  - `net_revenue`: `SUM(order_items.quantity * order_items.unit_price * (1 - order_items.discount_pct))` (Filter: `orders.status = 'completed'`)
  - `order_count`: `COUNT(DISTINCT orders.order_id)`
  - `average_order_value` (AOV): `ROUND(SUM(order_items.quantity * order_items.unit_price * (1 - order_items.discount_pct)) / COUNT(DISTINCT orders.order_id), 2)`
  - `discount_amount`: `SUM(order_items.quantity * order_items.unit_price * order_items.discount_pct)`
- **Synonyms Glossary**:
  - "turnover", "sales", "revenue", "income" -> `net_revenue`
  - "volume", "transactions", "orders" -> `order_count`
  - "aov", "basket size" -> `average_order_value`
  - "clients", "buyers", "accounts" -> `customers`
  - "items", "goods", "catalog" -> `products`

---

### Component: Semantic Graph Engine (`analytics_ai/semantic/graph.py`)

#### [NEW] [analytics_ai/semantic/graph.py](file:///home/rjayapalan/Documents/Projects/analytics-ai/analytics_ai/semantic/graph.py)
`SemanticGraph` class that:
1. Loads and validates `ontology.yaml` via Pydantic.
2. Builds an undirected `networkx.Graph` where nodes = entities and edges = join conditions.
3. `find_join_path(entity_a: str, entity_b: str) -> list[Relationship]`: Computes the shortest join path between any two entities.
4. `resolve_terms(query_text: str) -> ResolvedContext`: Matches business terms and synonyms against known entities and metrics using keyword / fuzzy matching.
5. `build_subgraph_prompt_context(entities: list[str], metrics: list[str]) -> str`: Returns a clean, minimal markdown representation of the tables, join paths, and metric formulas for LLM prompt injection (zero token waste, zero hallucination).

---

### Component: Automated Tests (`tests/test_semantic_graph.py`)

#### [NEW] [tests/test_semantic_graph.py](file:///home/rjayapalan/Documents/Projects/analytics-ai/tests/test_semantic_graph.py)
Tests:
- Ontology schema validation on load.
- Graph connectivity (assert all entities are reachable).
- Join path resolution:
  - `customers` to `products` must resolve via `customers -> orders -> order_items -> products`.
  - Direct join: `orders` to `customers`.
- Synonym and metric resolution:
  - Query "What was our total turnover by region?" resolves `net_revenue` metric and `customers` / `region`.
- Subgraph prompt context generation.

---

## Verification Plan

### Automated Tests
Run pytest with uv:
```bash
/home/linuxbrew/.linuxbrew/bin/uv run pytest tests/test_semantic_graph.py -v
```

### Manual Verification
1. Run a quick Python verification to print out the shortest join path:
   ```bash
   /home/linuxbrew/.linuxbrew/bin/uv run python -c "from analytics_ai.semantic.graph import get_semantic_graph; g = get_semantic_graph(); print(g.find_join_path('customers', 'products'))"
   ```
2. Update [PLAN.md](file:///home/rjayapalan/Documents/Projects/analytics-ai/PLAN.md) and [MILESTONES.md](file:///home/rjayapalan/Documents/Projects/analytics-ai/MILESTONES.md).
3. Draft Post #3 in `social-media.txt` covering how NetworkX prevents LLM join hallucination.
## Status: ✅ Completed & Verified

### Completed Deliverables:
1. **SQL Safety & AST Validator**: [safety.py](file:///home/rjayapalan/Documents/Projects/analytics-ai/analytics_ai/engine/safety.py) leveraging `SQLGlot` to parse DuckDB SQL AST, enforce read-only statements (`SELECT`, `WITH`), detect unauthorized operations (`DROP`, `DELETE`, `UPDATE`, `INSERT`, `ALTER`), block query stacking/semicolon chaining, and extract referenced table metadata.
2. **LLM Client with Mock Fallback**: [llm.py](file:///home/rjayapalan/Documents/Projects/analytics-ai/analytics_ai/engine/llm.py) wrapping `LiteLLM` across Gemini, OpenAI, and Ollama, paired with a deterministic mock response generator for offline and zero-cost local execution.
3. **Text-to-SQL Generator**: [sql_generator.py](file:///home/rjayapalan/Documents/Projects/analytics-ai/analytics_ai/engine/sql_generator.py) synthesizing natural language questions with the `SemanticGraph` context into safe, verified `SQLPlan` objects.
4. **Automated Tests**: [test_sql_safety.py](file:///home/rjayapalan/Documents/Projects/analytics-ai/tests/test_sql_safety.py) and [test_sql_generator.py](file:///home/rjayapalan/Documents/Projects/analytics-ai/tests/test_sql_generator.py) passing all 14 tests across AST security boundaries and DuckDB query execution.

---

# Implementation Plan: Milestone 3 — SQL Generation, Safety Guardrails & AST Validation

## Goal Description
Build the Text-to-SQL generation and safety layer. In this milestone:
1. We implement **AST-based SQL safety validation using `SQLGlot`** to guarantee that only safe, read-only analytical queries (`SELECT`, `WITH`) execute, blocking any destructive statements or SQL injections (`DROP`, `DELETE`, `UPDATE`, `ALTER`, command chaining).
2. We create an **LLM client wrapper using LiteLLM** that supports any provider (Gemini, OpenAI, Ollama) and includes an **offline / mock fallback** so development and tests run smoothly even without an active API key.
3. We build the **`SQLGenerator`** that marries the user's natural language question with the Semantic Graph prompt context to generate clean, valid DuckDB SQL.

---

## Learning Context: Why AST Validation Over Regex for SQL Safety?

As a seasoned data engineer, you know that string matching or regex-based SQL filtering is notoriously easy to bypass:
- Regex looking for `DROP` can be tricked with comments: `SELECT 1; /* safe comment */ DROP TABLE customers;`
- Subqueries or stacked queries can sneak in DML commands: `SELECT * FROM (DELETE FROM orders RETURNING *)`
- Multiple semicolon-separated queries can bypass naive checks.

### How Abstract Syntax Tree (AST) Validation Works with `sqlglot`:
Instead of treating SQL as raw text, `sqlglot` parses the string into a compiler tree structure (AST):
- **Root Node Verification**: The root expression must strictly be a `Select` or a `Union`/`CTE` (`With`) containing only `Select` statements.
- **Node Traversal**: We walk the entire syntax tree. If any disallowed node appears anywhere in the tree (such as `Insert`, `Update`, `Delete`, `Drop`, `Alter`, `Command`, `Create`), we immediately reject the query.
- **Dialect Validation**: It verifies syntax against the `duckdb` dialect, ensuring compatibility.

```mermaid
flowchart TD
    RawSQL["Generated SQL Query String"] --> Parser["sqlglot.parse(sql, read='duckdb')"]
    Parser --> AST["Abstract Syntax Tree (AST)"]
    AST --> CheckRoot{"Is Root expression\nSELECT or WITH?"}
    CheckRoot -- No --> Reject["Reject: Non-SELECT Statement"]
    CheckRoot -- Yes --> CheckNodes{"Contains any DDL/DML node\n(Drop, Insert, Delete, Alter)?"}
    CheckNodes -- Yes --> Reject["Reject: Unauthorized Operation"]
    CheckNodes -- No --> MultiCheck{"Multiple Statements\nin one string?"}
    MultiCheck -- Yes --> Reject["Reject: Stacked Statements Prohibited"]
    MultiCheck -- No --> Approved["Safe Read-Only SQL Query"]
```

---

## Proposed Changes

### Component 1: SQL Safety & AST Validator (`analytics_ai/engine/safety.py`)

#### [NEW] [analytics_ai/engine/safety.py](file:///home/rjayapalan/Documents/Projects/analytics-ai/analytics_ai/engine/safety.py)
Implements `validate_sql(sql: str) -> SQLValidationResult`:
- Parses SQL using `sqlglot`.
- Verifies dialect validity for DuckDB.
- Ensures exactly one statement is present (no semicolon-separated command stacking).
- Enforces strict read-only AST: only `exp.Select` or `exp.Union` (under CTE/With).
- Checks for forbidden AST nodes (`exp.Drop`, `exp.Insert`, `exp.Delete`, `exp.Update`, `exp.AlterTable`, `exp.Command`).
- Returns cleaned, normalized SQL or raises `SQLSecurityException` with a clear explanation.

---

### Component 2: Unified LLM Client with Mock Mode (`analytics_ai/engine/llm.py`)

#### [NEW] [analytics_ai/engine/llm.py](file:///home/rjayapalan/Documents/Projects/analytics-ai/analytics_ai/engine/llm.py)
Wrapper around `litellm.completion`:
- Reads model from config (e.g. `gemini/gemini-2.5-flash`, `gpt-4o-mini`, etc.).
- Checks if API keys are present in environment.
- If no API key is set or in mock/offline mode, provides a deterministic rule-based / template response for common queries so the entire pipeline can be tested and demonstrated end-to-end without spending credits or needing internet access.

---

### Component 3: Text-to-SQL Generator (`analytics_ai/engine/sql_generator.py`)

#### [NEW] [analytics_ai/engine/sql_generator.py](file:///home/rjayapalan/Documents/Projects/analytics-ai/analytics_ai/engine/sql_generator.py)
Orchestrates:
1. Identifying relevant entities & metrics from the user's question via `SemanticGraph`.
2. Assembling a focused prompt containing the exact table schemas, metric formulas, and join paths.
3. Querying the LLM with instructions:
   - Output clean DuckDB SQL inside a markdown block.
   - Use the approved metric expressions and join conditions.
   - Explain the reasoning briefly.
4. Extracting the SQL and passing it through `validate_sql`.
5. Returning a structured `SQLPlan` Pydantic model (`sql`, `reasoning`, `matched_entities`, `matched_metrics`).

---

### Component 4: Automated Tests (`tests/test_sql_safety.py` & `tests/test_sql_generator.py`)

#### [NEW] [tests/test_sql_safety.py](file:///home/rjayapalan/Documents/Projects/analytics-ai/tests/test_sql_safety.py)
Tests:
- Valid `SELECT` queries pass.
- Valid `WITH ... SELECT` (CTEs) pass.
- `DROP TABLE`, `DELETE FROM`, `UPDATE`, `INSERT` fail with security errors.
- Chained statements (`SELECT 1; DROP TABLE customers;`) fail.
- Syntax errors in SQL fail gracefully with lint errors.

#### [NEW] [tests/test_sql_generator.py](file:///home/rjayapalan/Documents/Projects/analytics-ai/tests/test_sql_generator.py)
Tests:
- End-to-end prompt building and SQL generation.
- Validating generated SQL is syntactically correct and passes safety checks.

---

## Verification Plan

### Automated Tests
Run pytest with uv:
```bash
/home/linuxbrew/.linuxbrew/bin/uv run pytest tests/test_sql_safety.py tests/test_sql_generator.py -v
```

### Manual Verification
1. Test safety checks via one-line CLI:
   ```bash
   /home/linuxbrew/.linuxbrew/bin/uv run python -c "from analytics_ai.engine.safety import validate_sql; print(validate_sql('SELECT * FROM customers'))"
   ```
2. Verify blocked dangerous query:
   ```bash
   /home/linuxbrew/.linuxbrew/bin/uv run python -c "from analytics_ai.engine.safety import validate_sql; validate_sql('DROP TABLE customers')"
   ```
3. Update [PLAN.md](file:///home/rjayapalan/Documents/Projects/analytics-ai/PLAN.md) and [MILESTONES.md](file:///home/rjayapalan/Documents/Projects/analytics-ai/MILESTONES.md).
4. Draft Post #4 in `social-media.txt` covering AST-level SQL validation vs naive regex.

---

## Status: ✅ Completed & Verified

### Completed Deliverables:
1. **Query Execution Engine**: [executor.py](file:///home/rjayapalan/Documents/Projects/analytics-ai/analytics_ai/engine/executor.py) executing AST-validated SQL safely in DuckDB, capturing latency in milliseconds, row counts, column schemas, and structured record dictionaries.
2. **Business Insight Summarizer**: [summarizer.py](file:///home/rjayapalan/Documents/Projects/analytics-ai/analytics_ai/engine/summarizer.py) turning raw tabular results into executive narratives, key bullet takeaways, and declarative `ChartRecommendation` specs (`bar`, `line`, `pie`, `metric_card`, `table`).
3. **End-to-End Analytics Pipeline**: [pipeline.py](file:///home/rjayapalan/Documents/Projects/analytics-ai/analytics_ai/engine/pipeline.py) uniting natural language questions, semantic graph resolution, SQL generation, DuckDB execution, and executive narrative reporting.
4. **Automated Tests**: [test_executor.py](file:///home/rjayapalan/Documents/Projects/analytics-ai/tests/test_executor.py) and [test_pipeline.py](file:///home/rjayapalan/Documents/Projects/analytics-ai/tests/test_pipeline.py) passing all 29 tests across the entire test suite.

---

# Implementation Plan: Milestone 4 — Query Execution & Business Insight Summarizer

## Goal Description
Complete the execution and interpretation phases of the core analytics pipeline:
1. Build a **safe Query Executor** that runs validated SQL queries against the local DuckDB database, capturing structured records, column metadata, execution latency, and row counts.
2. Build a **Business Insight Summarizer** that translates raw numbers into an executive summary, highlights anomalies/trends, and produces a structured chart recommendation (e.g. Vega-Lite or Chart.js compatible JSON) for frontend rendering.
3. Unify the stages into an **End-to-End Orchestration Pipeline** (`AnalyticsPipeline`): Natural Language Question -> Semantic Graph resolution -> Safe SQL generation -> DuckDB execution -> Executive Narrative + Chart Specification.

---

## Learning Context: Why Data Interpretation & Visualization Metadata Matter

In data engineering and BI:
1. **Data tables do not speak for themselves**: Business executives rarely want to read a 50-row tabular dump. They want the *narrative*: "Revenue grew 14% month-over-month, driven primarily by Electronics, while Return Rates in the West region increased by 3%."
2. **Context-Aware Summarization**: Giving an LLM the question, generated SQL reasoning, and the execution results enables it to produce grounded, accurate interpretations without hallucinating numbers outside the result set.
3. **Declarative Visualization Specs**: Rather than having the backend render static image charts (e.g., matplotlib PNGs), returning a declarative chart specification (chart type, x/y encodings, titles) allows any modern frontend, dashboard, or MCP client to render interactive, responsive charts seamlessly.

```mermaid
flowchart LR
    Q["User Question"] --> Pipeline["AnalyticsPipeline"]
    subgraph Core Pipeline
        Pipeline --> Gen["SQLGenerator\n(Semantic Graph + LiteLLM)"]
        Gen --> Safety["AST Safety Guard\n(SQLGlot)"]
        Safety --> Exec["QueryExecutor\n(DuckDB)"]
        Exec --> Summary["InsightSummarizer\n(LiteLLM Narrative + Chart Spec)"]
    end
    Summary --> Result["PipelineResult\n(Question, SQL, Data, Narrative, Chart)"]
```

---

## User Review Required

> [!NOTE]
> The summarizer will utilize our mock fallback when running without external LLM API keys (or during automated pytest runs), guaranteeing deterministic, instant test suite execution while fully supporting live Gemini / OpenAI models when configured.

---

## Proposed Changes

### Component 1: Query Execution Engine (`analytics_ai/engine/executor.py`)

#### [NEW] [analytics_ai/engine/executor.py](file:///home/rjayapalan/Documents/Projects/analytics-ai/analytics_ai/engine/executor.py)
Executes validated SQL against DuckDB safely:
- Accepts a validated query string or `SQLPlan`.
- Verifies query safety via `validate_sql` prior to execution.
- Connects to DuckDB via `get_db()`.
- Measures execution duration in milliseconds.
- Returns a structured `QueryResult` Pydantic model:
  - `columns`: list of column names
  - `column_types`: list of DuckDB column data types
  - `data`: list of dictionaries (records)
  - `row_count`: total records returned
  - `execution_time_ms`: duration in milliseconds
- Handles empty results or database runtime errors cleanly.

---

### Component 2: Business Insight Summarizer (`analytics_ai/engine/summarizer.py`)

#### [NEW] [analytics_ai/engine/summarizer.py](file:///home/rjayapalan/Documents/Projects/analytics-ai/analytics_ai/engine/summarizer.py)
Interprets tabular results into business takeaways and visualization suggestions:
- Models:
  - `ChartRecommendation`: chart type (`bar`, `line`, `pie`, `scatter`, `table`), title, x_axis, y_axis, description.
  - `BusinessInsight`: executive summary, key trends/anomalies (bullet points), recommendations, and optional `ChartRecommendation`.
- Constructs prompt containing:
  - Original user question.
  - Generated SQL & reasoning.
  - Sample of the query result rows (capped to prevent token bloat).
- Queries LLM (with deterministic mock fallback support for offline/testing).
- Parses and validates structured output into `BusinessInsight`.

---

### Component 3: End-to-End Analytics Pipeline (`analytics_ai/engine/pipeline.py`)

#### [NEW] [analytics_ai/engine/pipeline.py](file:///home/rjayapalan/Documents/Projects/analytics-ai/analytics_ai/engine/pipeline.py)
The unified entry point orchestrating the entire lifecycle:
- `AnalyticsPipeline` class with method: `run(question: str) -> PipelineResult`
- Returns unified `PipelineResult`:
  - `question`: User's original prompt
  - `sql_plan`: Generated SQL, reasoning, matched entities/metrics
  - `query_result`: Columns, rows, row count, execution latency
  - `insight`: Executive narrative, key takeaways, chart recommendation

---

### Component 4: Automated Tests (`tests/test_executor.py` & `tests/test_pipeline.py`)

#### [NEW] [tests/test_executor.py](file:///home/rjayapalan/Documents/Projects/analytics-ai/tests/test_executor.py)
Tests:
- Successful query execution against seed data (column names, types, row counts, record format).
- Query executor safety enforcement (rejects malicious queries).
- Empty result set handling.

#### [NEW] [tests/test_pipeline.py](file:///home/rjayapalan/Documents/Projects/analytics-ai/tests/test_pipeline.py)
Tests:
- End-to-end execution of `AnalyticsPipeline.run("What is our total revenue by product category?")`.
- Verifies complete propagation from question to SQL, DuckDB query execution, and structured narrative/chart output.
- Verifies behavior when questions yield no matching metrics or invalid queries.

---

## Verification Plan

### Automated Tests
Run pytest with uv:
```bash
/home/linuxbrew/.linuxbrew/bin/uv run pytest tests/test_executor.py tests/test_pipeline.py -v
```

### Manual Verification
1. Run a sample end-to-end question through the pipeline:
   ```bash
   /home/linuxbrew/.linuxbrew/bin/uv run python -c "from analytics_ai.engine.pipeline import AnalyticsPipeline; p = AnalyticsPipeline(); res = p.run('What is our total revenue by region?'); print(res.insight.summary); print(res.insight.chart_recommendation)"
   ```
2. Update [PLAN.md](file:///home/rjayapalan/Documents/Projects/analytics-ai/PLAN.md) and [MILESTONES.md](file:///home/rjayapalan/Documents/Projects/analytics-ai/MILESTONES.md).
3. Draft Post #5 in `social-media.txt` covering turning raw SQL results into executive narratives and declarative chart specs.


---

## Status: ✅ Completed & Verified

### Completed Deliverables:
1. **MCP Server**: [server.py](file:///home/rjayapalan/Documents/Projects/analytics-ai/analytics_ai/mcp/server.py) built on `mcp.server.mcpserver.MCPServer` (MCP 2.x) exposing 4 tools: `ask_business_question`, `inspect_ontology`, `generate_sql_only`, and `execute_analytics_sql`.
2. **Developer CLI**: [cli.py](file:///home/rjayapalan/Documents/Projects/analytics-ai/analytics_ai/cli.py) providing `ask`, `sql`, `ontology`, and interactive `repl` commands.
3. **Automated Tests**: [test_mcp_server.py](file:///home/rjayapalan/Documents/Projects/analytics-ai/tests/test_mcp_server.py) verifying tool registration, tool execution, SQL safety rejection, and CLI smoke tests (35/35 total tests passing).

# Implementation Plan: Milestone 5 — Model Context Protocol (MCP) Server & CLI

## Goal Description
Expose the entire Analytics AI pipeline over the **Model Context Protocol (MCP)** so any MCP-compatible client (Claude Desktop, Cursor, custom UIs) can discover and invoke our semantic layer, SQL generator, safe DuckDB executor, and insight summarizer, alongside a developer CLI for local terminal workflows.


---

## Status: ✅ Completed & Verified

### Completed Deliverables:
1. **User Guide, Walkthrough & Frontend Integration**: [README.md](file:///home/rjayapalan/Documents/Projects/analytics-ai/README.md) updated with architecture diagram, quickstart, CLI usage, MCP server configuration, and frontend chart integration guide.
2. **Final Sign-Off**: All 6 milestones in [PLAN.md](file:///home/rjayapalan/Documents/Projects/analytics-ai/PLAN.md) completed and verified with 35/35 passing tests.
