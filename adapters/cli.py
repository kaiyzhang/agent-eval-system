import subprocess
from .base import BaseAdapter


class CliAdapter(BaseAdapter):
    """
    Wraps a CLI agent. Sends input via stdin, reads response from stdout.

    Config example:
        adapter:
          type: cli
          command: ["python", "agent.py"]
          timeout: 30
    """

    def __init__(self, command: list, timeout: int = 30):
        self.command = command
        self.timeout = timeout

    def call(self, input: str, history: list = None) -> str:
        result = subprocess.run(
            self.command,
            input=input,
            capture_output=True,
            text=True,
            timeout=self.timeout,
        )
        if result.returncode != 0:
            raise RuntimeError(
                f"Agent exited with code {result.returncode}.\nstderr: {result.stderr}"
            )
        return result.stdout.strip()
