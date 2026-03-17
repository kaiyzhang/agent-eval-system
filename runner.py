"""
Eval Runner — entry point.

Usage:
    python runner.py <config_path> [--filter id1,id2,...]
"""

import argparse
import sys
import yaml
from pathlib import Path

from adapters.cli import CliAdapter
from adapters.http import HttpAdapter
from reporter import Reporter
from scorers.exact import ExactScorer
from scorers.contains import ContainsScorer
from scorers.json_field import JsonFieldScorer
from scorers.json_schema import JsonSchemaScorer
from scorers.llm_judge import LlmJudgeScorer

ADAPTERS = {
    "cli": CliAdapter,
    "http": HttpAdapter,
}

SCORERS = {
    "exact": ExactScorer,
    "contains": ContainsScorer,
    "json_fields": JsonFieldScorer,
    "json_schema": JsonSchemaScorer,
    "llm_judge": LlmJudgeScorer,
}

DEFAULT_SCORERS = ["contains"]


def load_yaml(path: str) -> dict | list:
    return yaml.safe_load(Path(path).read_text())


def build_adapter(adapter_cfg: dict):
    cfg = dict(adapter_cfg)
    adapter_type = cfg.pop("type")
    if adapter_type not in ADAPTERS:
        raise ValueError(f"Unknown adapter type '{adapter_type}'. Choose: {list(ADAPTERS)}")
    return ADAPTERS[adapter_type](**cfg)


def run_test(test: dict, adapter, global_scorers: list) -> dict:
    """Run a single test case. Returns result dict."""
    test_id = test["id"]

    # --- Call agent ---
    if "conversation" in test:
        # Multi-turn: send each user turn, collect last assistant response
        adapter.reset()
        response = ""
        history = []
        for turn in test["conversation"]:
            if turn["role"] == "user":
                response = adapter.call(turn["content"], history=history)
                history.append({"role": "user", "content": turn["content"]})
                history.append({"role": "assistant", "content": response})
    else:
        adapter.reset()
        response = adapter.call(test["input"])

    # --- Score ---
    expected = test.get("expected", {})
    scorer_names = test.get("scorers", global_scorers)

    failures = []
    for scorer_name in scorer_names:
        if scorer_name not in expected and scorer_name not in ("llm_judge",):
            continue  # skip scorer if no expected value provided for it
        if scorer_name not in SCORERS:
            continue
        scorer = SCORERS[scorer_name]()
        result = scorer.score(response, expected)
        if not result["pass"]:
            failures.append(f"[{scorer_name}] {result['reason']}")

    return {
        "id": test_id,
        "description": test.get("description", ""),
        "passed": len(failures) == 0,
        "response": response,
        "failures": failures,
    }


def main():
    parser = argparse.ArgumentParser(description="Run agent evals")
    parser.add_argument("config", help="Path to eval_config.yaml")
    parser.add_argument("--filter", help="Comma-separated test IDs to run", default="")
    parser.add_argument("--output", help="Write JSON results to this file", default="")
    args = parser.parse_args()

    config = load_yaml(args.config)
    dataset_path = Path(args.config).parent / config["dataset"]
    dataset = load_yaml(str(dataset_path))

    adapter = build_adapter(config["adapter"])
    global_scorers = config.get("scorers", DEFAULT_SCORERS)

    # Filter test cases if requested
    filter_ids = {x.strip() for x in args.filter.split(",") if x.strip()}
    tests = [t for t in dataset if not filter_ids or t["id"] in filter_ids]

    if not tests:
        print("No test cases found.")
        sys.exit(1)

    reporter = Reporter()
    results = []

    print(f"Running {len(tests)} test(s)...\n")
    for test in tests:
        result = run_test(test, adapter, global_scorers)
        results.append(result)
        reporter.print_result(result)

    reporter.print_summary(results, output_file=args.output or None)
    all_passed = all(r["passed"] for r in results)
    sys.exit(0 if all_passed else 1)


if __name__ == "__main__":
    main()
