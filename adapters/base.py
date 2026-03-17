from abc import ABC, abstractmethod


class BaseAdapter(ABC):
    @abstractmethod
    def call(self, input: str, history: list = None) -> str:
        """Send input to the agent, return its response as a string."""
        ...

    def reset(self):
        """Reset any conversation state between test cases."""
        pass
