from abc import ABC, abstractmethod


class BaseScorer(ABC):
    @abstractmethod
    def score(self, response: str, expected: dict) -> dict:
        """
        Returns {"pass": bool, "reason": str}
        """
        ...
