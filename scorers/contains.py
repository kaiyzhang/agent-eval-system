from .base import BaseScorer


class ContainsScorer(BaseScorer):
    """
    Checks substring presence/absence.

    Dataset usage:
        expected:
          contains: ["must have this", "and this"]        # all must be present
          contains_any: ["at least one", "of these"]      # at least one must be present
          not_contains: ["must not have this"]            # none must be present
    """

    def score(self, response: str, expected: dict) -> dict:
        lower = response.lower()

        # contains — all must be present
        for substr in expected.get("contains", []):
            if substr.lower() not in lower:
                return {"pass": False, "reason": f"expected to contain: {substr!r}"}

        # contains_any — at least one must be present
        any_list = expected.get("contains_any", [])
        if any_list and not any(s.lower() in lower for s in any_list):
            return {
                "pass": False,
                "reason": f"expected to contain at least one of: {any_list}",
            }

        # not_contains — none must be present
        for substr in expected.get("not_contains", []):
            if substr.lower() in lower:
                return {"pass": False, "reason": f"expected NOT to contain: {substr!r}"}

        return {"pass": True, "reason": "all contains checks passed"}
