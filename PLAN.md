# Project Implementation Plan: AI Analytics Agent (Text-to-SQL + Semantic Ontology + MCP)

## Overview & Goal
Build a Proof of Concept (POC) conversational business analytics system where:
1. A user asks a plain-English business question.
2. An LLM interprets business intent and maps it through a **Semantic & Ontology Knowledge Graph**.
3. The system generates a valid, safe SQL query.
4. The query runs against an analytical database (DuckDB).
5. The result is interpreted by an LLM into executive takeaways and visualization recommendations.
6. The entire pipeline is exposed via a **Model Context Protocol (MCP)** server so any client can plug into it.

```mermaid
flowchart LR
    Client["Client / User\n(MCP Client, Chat, Dashboard)"] <-->|MCP Protocol (stdio/SSE)| MCP["MCP Server\n(FastMCP / mcp)"]
    subgraph Core Pipeline
        MCP --> NLU["1. Intent & Entity Extraction\n(LLM)"]
        NLU --> Ontology["2. Semantic & Ontology Graph\n(NetworkX / YAML Schema)"]
        Ontology --> SQLGen["3. Constrained SQL Generation\n(LLM + Schema & Metric Definitions)"]
        SQLGen --> Validation["4. SQL Safety & Lint Check\n(Read-only, AST check via SQLGlot)"]
        Validation --> DB[("5. Database Engine\n(DuckDB Local Store)")]
        DB --> Interpretation["6. Business Insights & Summary\n(LLM)"]
    end
    Interpretation --> MCP
```

---

## Pedagogical & Milestone Approach
- **Learning First**: Every milestone begins with an explanation of fundamental concepts (why DuckDB? why an ontology graph instead of raw schema dumping? why SQLGlot AST validation? why MCP?).
- **Milestone Gates**: Each milestone is implemented, tested with `pytest`, verified, and reviewed before moving to the next.
- **Strict Verification**: No assumptions, no hallucinated schemas or queries.

---

## Milestones Roadmap

### Milestone 1: Environment Setup, Project Scaffolding & Sample Data Engine
**Core Concepts to Learn**: Modern Python packaging with `uv`, why DuckDB is chosen for analytical workloads (columnar storage vs row-oriented OLTP).
- [x] Initialize `pyproject.toml` with `uv` (FastMCP, DuckDB, Pydantic v2, NetworkX, SQLGlot, LiteLLM/Google-GenAI).
- [x] Create `.env.example` and configuration loader (`analytics_ai/config.py`).
- [x] Create synthetic e-commerce seed data generator (`analytics_ai/data/seed.py`):
  - Tables: `customers`, `products`, `orders`, `order_items`.
- [x] Create DuckDB connection and query execution helper (`analytics_ai/data/db.py`).
- [x] **Tests & Verification**: Write `tests/test_db_seed.py` to verify DuckDB creation, row counts, and data integrity.

---

### Milestone 2: Semantic Layer & Business Ontology Graph
**Core Concepts to Learn**: What a Semantic Layer is; why direct Text-to-SQL fails in enterprise schemas without an ontology graph; using `NetworkX` to calculate valid shortest join paths and metric derivations.
- [x] Define Pydantic models for the semantic layer (`analytics_ai/semantic/models.py`):
  - `Entity`, `Attribute`, `Metric`, `Relationship` (join conditions), `Synonym`.
- [x] Author declarative business ontology (`analytics_ai/semantic/ontology.yaml`):
  - Define metrics: `gross_revenue`, `net_revenue`, `average_order_value (AOV)`, `order_count`.
  - Define entities & joins between `customers`, `orders`, `order_items`, `products`.
- [x] Implement `SemanticGraph` with NetworkX (`analytics_ai/semantic/graph.py`):
  - Graph representation of entities as nodes and relationships as edges.
  - Shortest-path join path resolver.
  - Term/synonym resolver mapping user language to canonical entities and metrics.
- [x] **Tests & Verification**: Write `tests/test_semantic_graph.py` to test pathfinding, metric resolution, and synonym lookup.

---

### Milestone 3: SQL Generation, Safety Guardrails & AST Validation
**Core Concepts to Learn**: Prompt engineering with semantic constraints; SQL Injection and unauthorized DDL/DML risks; Abstract Syntax Trees (AST) with `sqlglot` to enforce read-only execution.
- [x] Implement LLM client abstraction (`analytics_ai/engine/llm.py`):
  - Support Gemini and OpenAI-compatible endpoints with fallback mock for local/offline testing.
- [x] Implement AST validator & SQL safety guard (`analytics_ai/engine/safety.py`):
  - Enforce `SELECT` / `WITH` only.
  - Reject `DROP`, `DELETE`, `UPDATE`, `INSERT`, `ALTER`, or chained commands.
- [x] Implement Text-to-SQL generator (`analytics_ai/engine/sql_generator.py`):
  - Prompt construction using semantic context (only relevant tables, joins, and metric formulas).
  - SQL generation and validation cycle.
- [x] **Tests & Verification**: Write `tests/test_sql_safety.py` and `tests/test_sql_generator.py`.

---

### Milestone 4: Query Execution & Business Insight Summarizer
**Core Concepts to Learn**: Translating raw tabular data into narrative insights; structured chart metadata (Vega-Lite / Chart.js spec) for downstream visualization.
- [x] Implement query executor (`analytics_ai/engine/executor.py`):
  - Run SQL against DuckDB, return structured records, column types, row count, execution time.
- [x] Implement business summarizer (`analytics_ai/engine/summarizer.py`):
  - LLM prompt taking the user question + generated SQL + query results.
  - Generates executive narrative, key anomalies/trends, and visualization recommendation JSON.
- [x] Implement end-to-end orchestration pipeline (`analytics_ai/engine/pipeline.py`).
- [x] **Tests & Verification**: Write `tests/test_executor.py` and `tests/test_pipeline.py`.

---

### Milestone 5: Model Context Protocol (MCP) Server & CLI
**Core Concepts to Learn**: How MCP works (JSON-RPC protocol over stdio); creating tools and resources that any AI client or UI can invoke.
- [x] Build FastMCP server (`analytics_ai/mcp/server.py`):
  - Tool 1: `ask_business_question(question: str)` -> Full end-to-end answer + SQL + summary + chart spec.
  - Tool 2: `inspect_ontology(entity_or_metric: Optional[str])` -> Returns business glossary & relationships.
  - Tool 3: `generate_sql_only(question: str)` -> Generates & explains SQL without execution.
  - Tool 4: `execute_analytics_sql(sql: str)` -> Direct read-only query execution tool.
- [x] Build developer CLI runner (`analytics_ai/cli.py`) for terminal interaction.
- [x] **Tests & Verification**: Write `tests/test_mcp_server.py` testing tool registration and execution.

---

### Milestone 6: Documentation, Walkthrough & Future Extensions
- [x] Create detailed walkthrough artifact and user guide.
- [x] Document frontend integration guide (how a dashboard or visualization library consumes the MCP output).
- [x] Final end-to-end review and sign-off.
