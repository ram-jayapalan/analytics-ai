"""Developer CLI Runner for Analytics AI.

Provides terminal commands to ask business questions, generate SQL,
inspect the business ontology, or run an interactive REPL.
"""

import argparse
import json
import sys

from analytics_ai.engine.pipeline import AnalyticsPipeline
from analytics_ai.engine.sql_generator import SQLGenerator
from analytics_ai.semantic.graph import get_semantic_graph


def run_question(question: str, as_json: bool = False) -> None:
    """Runs a natural language question through the full AnalyticsPipeline."""
    pipeline = AnalyticsPipeline()
    result = pipeline.run(question)
    if as_json:
        print(json.dumps(result.model_dump(), indent=2, default=str))
    else:
        print(result.to_markdown())


def run_sql_only(question: str) -> None:
    """Generates and prints validated SQL without executing it."""
    generator = SQLGenerator()
    plan = generator.generate_plan(question)
    print(f"Question: {plan.user_question}")
    print(f"Matched Entities: {', '.join(plan.matched_entities) or 'None'}")
    print(f"Matched Metrics: {', '.join(plan.matched_metrics) or 'None'}")
    print(f"\nSQL:\n{plan.generated_sql}")
    print(f"\nReasoning: {plan.reasoning}")


def run_ontology(target: str | None = None) -> None:
    """Prints the semantic ontology overview or details for a specific entity/metric."""
    graph = get_semantic_graph()
    if target:
        entity = graph.get_entity(target)
        if entity:
            print(json.dumps(entity.model_dump(), indent=2))
            return
        metric = graph.get_metric(target)
        if metric:
            print(json.dumps(metric.model_dump(), indent=2))
            return
        print(f"No entity or metric found matching '{target}'.", file=sys.stderr)
        sys.exit(1)

    print("Entities:", ", ".join(e.name for e in graph.ontology.entities))
    print("Metrics:", ", ".join(m.name for m in graph.ontology.metrics))


def run_repl() -> None:
    """Interactive terminal loop for asking business questions."""
    print("Analytics AI Interactive CLI (type 'exit' or 'quit' to stop)")
    pipeline = AnalyticsPipeline()
    while True:
        try:
            question = input("\nanalytics-ai> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting.")
            break
        if not question:
            continue
        if question.lower() in ("exit", "quit"):
            break
        result = pipeline.run(question)
        print()
        print(result.to_markdown())


def main(argv: list[str] | None = None) -> None:
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        prog="analytics-ai",
        description="Developer CLI for Analytics AI (Semantic Text-to-SQL + DuckDB)",
    )
    subparsers = parser.add_subparsers(dest="command")

    ask_parser = subparsers.add_parser("ask", help="Ask a business question end-to-end")
    ask_parser.add_argument("question", help="Natural language question")
    ask_parser.add_argument("--json", action="store_true", help="Output raw JSON")

    sql_parser = subparsers.add_parser("sql", help="Generate SQL without executing")
    sql_parser.add_argument("question", help="Natural language question")

    ont_parser = subparsers.add_parser("ontology", help="Inspect the business ontology")
    ont_parser.add_argument("target", nargs="?", default=None, help="Optional entity or metric name")

    subparsers.add_parser("repl", help="Start interactive question-answering REPL")

    args = parser.parse_args(argv)

    if args.command == "ask":
        run_question(args.question, as_json=args.json)
    elif args.command == "sql":
        run_sql_only(args.question)
    elif args.command == "ontology":
        run_ontology(args.target)
    elif args.command == "repl":
        run_repl()
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
