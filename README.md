# Agent Eval System

A lightweight, language-agnostic evaluation framework for AI agents.

Test any agent — Python CLI, TypeScript HTTP service, Java HTTP service, or anything else — using one shared dataset.

## How it works

```
dataset.yaml          ← shared test cases (language-agnostic)
eval_config.yaml      ← per-project config (which adapter + where is the agent)
runner.py             ← eval engine (reads config, calls agent, scores, reports)
```

## Quick Start

**1. Install**
```bash
pip install -r requirements.txt
```

**2. Add a config to your project**

For a CLI agent:
```yaml
# your-project/evals/eval_config.yaml
adapter:
  type: cli
  command: ["python", "agent.py"]
dataset: ../../agent-eval-system/datasets/dataset.yaml
```

For an HTTP agent:
```yaml
# your-project/evals/eval_config.yaml
adapter:
  type: http
  url: http://localhost:3000/chat
  request_key: message
  response_key: response
dataset: ../../agent-eval-system/datasets/dataset.yaml
```

**3. Run**
```bash
python runner.py your-project/evals/eval_config.yaml

# Run specific tests only
python runner.py your-project/evals/eval_config.yaml --filter greeting,json_output
```

## Scorer Types

| Scorer | Description |
|---|---|
| `exact` | Response must equal expected string exactly |
| `contains` | Response must contain all listed substrings |
| `contains_any` | Response must contain at least one listed substring |
| `not_contains` | Response must not contain any listed substrings |
| `json_fields` | Extract JSON from response, check specific field values |
| `json_schema` | Extract JSON from response, validate against JSON Schema |
| `llm_judge` | LLM evaluates response against a natural language rubric |

## CI Integration

```yaml
# .github/workflows/eval.yml
- name: Run evals
  run: python runner.py evals/eval_config.yaml
```

For HTTP agents, start your server first, then run the eval.

## Project Structure

```
agent-eval-system/
├── runner.py              ← entry point
├── adapters/
│   ├── cli.py             ← wraps CLI subprocess agents
│   └── http.py            ← wraps HTTP service agents
├── scorers/
│   ├── exact.py
│   ├── contains.py
│   ├── json_field.py
│   ├── json_schema.py
│   └── llm_judge.py
├── reporter.py
├── datasets/
│   └── dataset.yaml       ← example shared dataset
└── examples/
    ├── cli_config.yaml
    └── http_config.yaml
```

## Adding a New Test Case

Edit `datasets/dataset.yaml` — all projects pick it up automatically on next run.

## Design Doc

See [DESIGN.md](./DESIGN.md) for full architecture decisions.
