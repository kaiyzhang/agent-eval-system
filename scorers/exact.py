from .base import BaseScorer


class ExactScorer(BaseScorer):
    """
    Response must exactly equal expected["equals"] (after stripping whitespace).

    Dataset usage:
        expected:
          equals: "the exact response string"
    """

    def score(self, response: str, expected: dict) -> dict:
        if "equals" not in expected:
            return {"pass": True, "reason": "skipped (no 'equals' key)"}

        expected_val = expected["equals"].strip()
        actual = response.strip()
        if actual == expected_val:
            return {"pass": True, "reason": "exact match"}
        return {
            "pass": False,
            "reason": f"expected exactly: {expected_val!r}\n  got: {actual!r}",
        }
