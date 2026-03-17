import json
import re
from .base import BaseScorer


def extract_json(text: str) -> dict | list | None:
    """Extract the first JSON object or array from a string."""
    # Try fenced code block first
    m = re.search(r"```(?:json)?\n([\s\S]*?)\n```", text)
    if m:
        return json.loads(m.group(1))
    # Try bare JSON object/array
    m = re.search(r"(\{[\s\S]*\}|\[[\s\S]*\])", text)
    if m:
        return json.loads(m.group(1))
    return None


class JsonFieldScorer(BaseScorer):
    """
    Extracts JSON from the response and checks specific field values.
    Supports dot-notation paths (e.g. "credentials.username").

    Dataset usage:
        expected:
          json_fields:
            host: "localhost"
            port: 5432
            "credentials.username": "admin"
    """

    def score(self, response: str, expected: dict) -> dict:
        if "json_fields" not in expected:
            return {"pass": True, "reason": "skipped (no 'json_fields' key)"}

        try:
            obj = extract_json(response)
        except (json.JSONDecodeError, TypeError) as e:
            return {"pass": False, "reason": f"could not parse JSON from response: {e}"}

        if obj is None:
            return {"pass": False, "reason": "no JSON found in response"}

        for path, expected_val in expected["json_fields"].items():
            # Resolve dot-notation path
            parts = path.split(".")
            actual = obj
            try:
                for part in parts:
                    actual = actual[part] if isinstance(actual, dict) else actual[int(part)]
            except (KeyError, IndexError, TypeError):
                return {"pass": False, "reason": f"field '{path}' not found in JSON"}

            if actual != expected_val:
                return {
                    "pass": False,
                    "reason": f"field '{path}': expected {expected_val!r}, got {actual!r}",
                }

        return {"pass": True, "reason": "all JSON field checks passed"}
