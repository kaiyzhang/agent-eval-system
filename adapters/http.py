import uuid
import requests
from .base import BaseAdapter


class HttpAdapter(BaseAdapter):
    """
    Wraps an HTTP agent. Sends POST request, reads response from JSON body.

    Config example:
        adapter:
          type: http
          url: http://localhost:3000/chat
          request_key: message       # key to send input under (default: message)
          response_key: response     # key to read output from (default: response)
          session_key: session_id    # key for session tracking (default: session_id)
          timeout: 30
    """

    def __init__(
        self,
        url: str,
        request_key: str = "message",
        response_key: str = "response",
        session_key: str = "session_id",
        timeout: int = 30,
    ):
        self.url = url
        self.request_key = request_key
        self.response_key = response_key
        self.session_key = session_key
        self.timeout = timeout
        self._session_id = None

    def call(self, input: str, history: list = None) -> str:
        payload = {self.request_key: input}
        if self._session_id:
            payload[self.session_key] = self._session_id

        resp = requests.post(self.url, json=payload, timeout=self.timeout)
        resp.raise_for_status()

        data = resp.json()
        self._session_id = data.get(self.session_key, self._session_id)

        if self.response_key not in data:
            raise ValueError(
                f"Response key '{self.response_key}' not found in response: {data}"
            )
        return str(data[self.response_key])

    def reset(self):
        self._session_id = str(uuid.uuid4())
