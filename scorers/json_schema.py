import json
from .base import BaseScorer
from .json_field import extract_json

try:
    import jsonschema
    HAS_JSONSCHEMA = True
except ImportError:
    HAS_JSONSCHEMA = False


class JsonSchemaScorer(BaseScorer):
    """
    Extracts JSON from the response and validates it against a JSON Schema.

    Requires: pip install jsonschema

    Dataset usage:
        expected:
          json_schema:
            type: object
            required: [host, port]
            properties:
              host:
                type: string
              port:
                type: integer
                minimum: 1
                maximum: 65535
    """

    def score(self, response: str, expected: dict) -> dict:
        if "json_schema" not in expected:
            return {"pass": True, "reason": "skipped (no 'json_schema' key)"}

        if not HAS_JSONSCHEMA:
            return {"pass": False, "reason": "jsonschema package not installed (pip install jsonschema)"}

        try:
            obj = extract_json(response)
        except (json.JSONDecodeError, TypeError) as e:
            return {"pass": False, "reason": f"could not parse JSON: {e}"}

        if obj is None:
            return {"pass": False, "reason": "no JSON found in response"}

        try:
            jsonschema.validate(obj, expected["json_schema"])
            return {"pass": True, "reason": "JSON schema valid"}
        except jsonschema.ValidationError as e:
            return {"pass": False, "reason": f"schema validation failed: {e.message}"}
