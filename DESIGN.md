# Shared AI Agent Evaluation System — Design Doc

## Background

We have multiple AI agent projects written in different languages (Python, TypeScript, Java). Each project has its own way of being invoked — some are CLI tools, some are HTTP services with a UI. Currently, evaluation logic and test cases are duplicated per project and hard to maintain.

We need a single eval system that can test any agent regardless of language or invocation method, using one shared set of test cases.

---

## Goals

- One shared dataset of test cases, reused across all projects
- The eval runner works with any agent: Python CLI, TypeScript HTTP service, Java HTTP service, or any future language
- Each project only needs a small config file to integrate — no eval logic lives in the project itself
- Easy to run locally during development
- Easy to plug into CI (runs on every code change)
- Simple to extend: adding a new test case means editing one file, not touching any project

## Non-Goals

- Not building a hosted eval service or dashboard
- Not replacing existing unit/integration tests in each project
- Not doing performance/load testing
- No dependency on any third-party eval framework

---

## Architecture Overview

The system has three layers:

**Layer 1 — Shared Dataset**
A language-agnostic YAML file containing all test cases. Each test case defines an input and what the expected output should look like (exact match, contains, schema, or LLM judge criteria). This file lives in a shared repository and is the single source of truth.

**Layer 2 — Eval Runner**
A Python script that is the eval engine. It reads a dataset and a project-level config, invokes the agent under test via the appropriate adapter, scores the response, and reports results. The runner itself never changes — only the config changes per project.

**Layer 3 — Agent Adapters**
Thin wrappers that normalize how the runner talks to any agent. There are exactly two adapter types:
- **CLI Adapter**: invokes a command, passes input via stdin, reads output from stdout
- **HTTP Adapter**: sends a POST request to a local endpoint, reads the response field from JSON

Each project picks one of these two adapter types and provides the relevant parameters (command or URL) in a config file.

---

## Standard Agent Protocol

For the eval system to work, each agent must implement one of the following interfaces. This is the only requirement placed on agent projects.

**CLI Protocol**
The agent accepts a plain string on stdin and writes a plain string to stdout. One invocation = one turn. The agent should exit cleanly after writing output.

**HTTP Protocol**
The agent exposes a POST endpoint that accepts a JSON body with a configurable input key (e.g. `message`) and returns a JSON body with a configurable output key (e.g. `response`). The agent server is expected to be running before eval starts.

For multi-turn conversation tests, the HTTP adapter optionally supports a `session_id` field to maintain conversation state across turns within a single test case.

---

## Components

### 1. Shared Dataset (`dataset.yaml`)

Lives in a central location (shared repo or monorepo package). Contains a list of test cases. Each test case has:

- **id**: unique identifier
- **description**: human-readable label
- **input**: the message sent to the agent (for single-turn tests)
- **conversation**: list of turns (for multi-turn tests) — each turn has a role and content
- **expected**: one or more assertions (see Scoring section below)
- **scorers**: optional list to override which scoring methods to use for this test case

### 2. Project Eval Config (`eval_config.yaml`)

Lives inside each project's repository, typically in an `evals/` folder. Contains:

- **adapter type**: `cli` or `http`
- **adapter parameters**: command (for CLI) or URL + request/response key names (for HTTP)
- **dataset path**: relative or absolute path to the shared dataset file
- **optional overrides**: timeout, which test case IDs to include or exclude

### 3. Eval Runner (`runner.py`)

The main entry point. Accepts a path to a project's eval config as its only argument. Responsibilities:

- Load the dataset and config
- Instantiate the correct adapter
- For each test case: invoke the adapter, collect the response, run all scorers, record pass/fail
- Print a summary report to stdout
- Exit with code 0 if all tests pass, non-zero otherwise (so CI can detect failure)

### 4. Adapters

**CLI Adapter**
Spawns a subprocess with the configured command, pipes the test input to stdin, captures stdout as the agent's response. Handles timeout. Does not maintain state between test cases — each test case is a fresh invocation unless the test is multi-turn, in which case turns are piped sequentially within one process session (if the agent supports it).

**HTTP Adapter**
Sends POST requests to the configured endpoint. Maintains a session ID across turns within a multi-turn test case. Resets session between test cases by either omitting the session ID or calling a reset endpoint if one is configured.

### 5. Scorers

Scoring is modular. Multiple scorers can be applied to one test case. A test case passes only if all scorers pass.

**Exact Match**
The agent's response must equal the expected string exactly (after optional whitespace normalization).

**Contains**
The response must contain one or more expected substrings. Supports case-insensitive mode.

**JSON Field Match**
For cases where the response contains JSON (possibly embedded in surrounding text): extract the JSON block, then check that specific fields match expected values. Supports exact field match or subset match (only check fields listed in expected, ignore the rest).

**JSON Schema**
Extract JSON from the response, validate it against a JSON Schema definition. Useful for checking structure without caring about specific values.

**LLM Judge**
Send the agent's response and a natural-language rubric to a separate LLM (configurable). The judge returns pass/fail and a one-sentence reason. Used for open-ended responses where exact matching is not appropriate.

### 6. Reporter

Outputs results to stdout in a human-readable format showing each test case ID, pass/fail status, and failure details. Optionally writes a JSON results file for CI artifact upload. Exit code reflects overall pass/fail.

---

## Repository Structure

```
eval-shared/                  ← standalone repo or monorepo package
├── runner.py                 ← eval engine entry point
├── adapters/
│   ├── cli.py
│   └── http.py
├── scorers/
│   ├── exact.py
│   ├── contains.py
│   ├── json_field.py
│   ├── json_schema.py
│   └── llm_judge.py
├── reporter.py
└── datasets/
    └── dataset.yaml          ← shared test cases

python-agent/
└── evals/
    └── eval_config.yaml      ← adapter: cli, points to shared dataset

ts-agent/
└── evals/
    └── eval_config.yaml      ← adapter: http, points to shared dataset

java-agent/
└── evals/
    └── eval_config.yaml      ← adapter: http, points to shared dataset
```

---

## Dataset Format (schema)

Each test case supports either a single-turn or multi-turn format.

**Single-turn test case fields:**
- `id` (string, required)
- `description` (string, optional)
- `input` (string, required for single-turn)
- `expected` (object, required) — contains scorer-specific fields:
  - `equals` — exact string
  - `contains` / `contains_any` — list of strings
  - `not_contains` — list of strings
  - `json_fields` — map of field path to expected value
  - `json_schema` — JSON Schema object
  - `llm_judge` — natural language rubric string
- `scorers` (list, optional) — override which scorers to run

**Multi-turn test case fields:**
- `id`, `description` same as above
- `conversation` — list of objects, each with `role` (`user` or `expected_assistant`) and `content`
- `expected` — applied to the final assistant response

---

## Project Integration Steps

For any new project to integrate with this eval system:

1. Add a small `evals/eval_config.yaml` to the project repo specifying the adapter type and parameters
2. Point `dataset` to the shared dataset path (either via relative path, git submodule, or a download step in CI)
3. Add a CI step that:
   - (For HTTP agents) starts the agent server
   - Runs `python runner.py evals/eval_config.yaml`
   - (For HTTP agents) stops the server

That is the entire integration surface. No eval code lives in the project.

---

## CI Integration

Each project's CI workflow should have an eval job that:

1. Checks out the eval-shared repo (or installs it as a package)
2. Fetches or references the shared dataset
3. Starts the agent if it's an HTTP-based agent (and waits for it to be ready)
4. Runs the eval runner with the project's config file
5. Uploads the JSON results file as a CI artifact
6. Fails the job if the runner exits with a non-zero code

The eval job should run on every push and pull request so regressions are caught immediately.

---

## Local Development

Developers can run evals locally the same way as CI:

```
python runner.py evals/eval_config.yaml
```

For HTTP-based agents, they start their dev server first, then run the command. For CLI agents, no server is needed.

A `--filter` flag on the runner allows running only specific test case IDs during development to speed up iteration.

---

## Extensibility

**Adding a new test case**: edit `dataset.yaml` only. All projects automatically pick up the new test on next eval run.

**Adding a new project**: add one `eval_config.yaml` to the project, add one CI step. Nothing else changes.

**Adding a new scorer**: add one file under `scorers/`, register it in the runner. Existing test cases are unaffected.

**Adding a new adapter type** (e.g. gRPC, WebSocket): add one file under `adapters/`, add the type name to the runner's adapter registry.
