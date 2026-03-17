import json
import os
from .base import BaseScorer


class LlmJudgeScorer(BaseScorer):
    """
    Uses an LLM to evaluate the response against a natural language rubric.

    Requires: ANTHROPIC_API_KEY env var

    Dataset usage:
        expected:
          llm_judge: "Response explains the deploy process and mentions Thursday"
    """

    def score(self, response: str, expected: dict) -> dict:
        if "llm_judge" not in expected:
            return {"pass": True, "reason": "skipped (no 'llm_judge' key)"}

        rubric = expected["llm_judge"]

        try:
            import anthropic
        except ImportError:
            return {"pass": False, "reason": "anthropic package not installed (pip install anthropic)"}

        api_key = os.environ.get("ANTHROPIC_API_KEY")
        if not api_key:
            return {"pass": False, "reason": "ANTHROPIC_API_KEY not set"}

        client = anthropic.Anthropic(api_key=api_key)
        message = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=200,
            messages=[
                {
                    "role": "user",
                    "content": f"""Evaluate whether this AI response meets the criteria below.

Criteria: {rubric}

Response:
{response}

Reply with JSON only, no other text: {{"pass": true or false, "reason": "one sentence explanation"}}""",
                }
            ],
        )

        try:
            result = json.loads(message.content[0].text)
            return {"pass": bool(result["pass"]), "reason": result.get("reason", "")}
        except (json.JSONDecodeError, KeyError) as e:
            return {"pass": False, "reason": f"LLM judge returned unexpected format: {e}"}
