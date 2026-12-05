# Agent Instructions & Project Guidelines

Project Plan: @PLAN.md
Milestones Log: @MILESTONES.md

## Tech Stack
- **Language & Runtime**: Python 3.12+ managed via `uv`
- **Interface & Protocol**: FastMCP / `mcp` (Model Context Protocol stdio/SSE)
- **Database Engine**: DuckDB (in-process analytical OLAP database)
- **Data Modeling & Validation**: Pydantic v2, PyYAML
- **Semantic & Ontology Graph**: NetworkX
- **SQL Analysis & Safety**: SQLGlot (AST parsing, dialect validation, read-only enforcement)
- **LLM Abstraction**: LiteLLM (standardized unified interface across Gemini, OpenAI, Anthropic, Ollama)

## Core Working Principles & Learning-First Approach
1. **Beginner-Friendly & Learning Focused**:
   - The user is new to this project and concepts. Focus on learning, depth of understanding, and clarity rather than raw implementation speed.
   - Explain the "why" behind design decisions, data structures, and architectural patterns before and during implementation.
   - Walk through code clearly, avoiding unnecessary jargon, or defining terms when introduced.
2. **No Assumptions & Zero Hallucination**:
   - Do not assume missing requirements or invent behaviors.
   - If anything is ambiguous, pause and ask clear, direct questions until alignment is achieved.
3. **Milestone-Driven Workflow**:
   - The implementation is divided strictly into sequential milestones.
   - For each milestone:
     1. Align on the concept and planned code.
     2. Implement the milestone's components.
     3. Write and run targeted automated tests (`pytest`) and manual verification steps.
     4. Review the results and learnings with the user before transitioning to the next milestone.
   - Update `PLAN.md` with checklist status (`- [x]`) as each milestone is verified and signed off.
4. **Building in Public (Social Media Content)**:
   - Maintain `social-media.txt` (listed in `.gitignore`) throughout the lifecycle of the project.
   - Tone & Persona: Grounded, authentic, casual, and punchy. Reflective of a seasoned data engineer (10+ years with pipelines, modeling, SQL) exploring the agentic/ontology AI space for the first time. Keep posts short and easy to read (avoid wall-of-text or overly dense paragraphs). Focus on real trade-offs and engaging fellow practitioners.
   - Periodically append high-engagement, value-packed LinkedIn post drafts highlighting architectural insights, challenges solved, lessons learned, and progress milestones to engage the tech community.

## Coding Rules & Standards
1. **Modularity & Separation of Concerns**:
   - `analytics_ai/data/`: Seeding and database connection handling.
   - `analytics_ai/semantic/`: Ontology loading, graph traversal, metric resolution.
   - `analytics_ai/engine/`: LLM integration, SQL generation, execution, and summarization.
   - `analytics_ai/mcp/`: MCP server and tool registrations.
2. **Type Hints**: Strict type annotations across all function signatures and data structures using Python typing / Pydantic models.
3. **SQL Safety**:
   - Only allow read-only queries (`SELECT`, `WITH`).
   - Validate queries through SQLGlot AST checks before execution. Disallow `DROP`, `DELETE`, `UPDATE`, `INSERT`, `ALTER`, or execution of multiple semicolon-separated statements.
4. **Environment & Secrets**: Never hardcode credentials or API keys. Always read from environment variables (`.env`).
5. **Clean Code**: Keep functions concise, self-documenting, and avoid bloated monolithic files.

## Testing & Quality Assurance
- **Framework**: `pytest`
- **Test Locations**: Under `tests/` matching module hierarchy (e.g., `tests/test_semantic_graph.py`, `tests/test_sql_safety.py`, `tests/test_mcp_tools.py`).
- **Execution**: Run with `uv run pytest tests/` on a per-milestone basis.
- **Coverage**: Include unit tests for ontology graph paths, metric calculations, SQL safety guards, and mock-based LLM engine integration.

## Plan Tracking
- **Single Source of Truth**: All work follows [PLAN.md](file:///home/rjayapalan/Documents/Projects/analytics-ai/PLAN.md).
