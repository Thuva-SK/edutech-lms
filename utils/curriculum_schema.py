"""Curriculum schema validation utilities.
Provides a simple JSON Schema for uploaded curriculum payloads and a validator wrapper.
"""

from jsonschema import Draft7Validator

# A permissive base schema for curriculum JSON.
# This enforces that the top-level is an object containing grades or subjects.

CURRICULUM_SCHEMA = {
    "$schema": "http://json-schema.org/draft-07/schema#",
    "type": "object",
    "required": ["grades"],
    "properties": {
        "grades": {
            "type": "object",
            "minProperties": 1,
            "additionalProperties": {
                "type": "object",
                "minProperties": 1,
                "additionalProperties": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "required": ["id", "title", "learningObjectives"],
                        "properties": {
                            "id": {"type": "string"},
                            "title": {"type": "string"},
                            "description": {"type": "string"},
                            "learningObjectives": {
                                "type": "array",
                                "items": {"type": "string"},
                                "minItems": 1,
                            },
                            "topics": {"type": "array", "items": {"type": "string"}},
                        },
                        "additionalProperties": False,
                    },
                },
            },
        },
        "meta": {
            "type": "object",
            "description": "Optional metadata like curriculum owner, notes",
            "additionalProperties": True,
        },
    },
    "additionalProperties": False,
}

validator = Draft7Validator(CURRICULUM_SCHEMA)


def validate_curriculum(payload):
    """Validate a curriculum payload against the schema.

    Returns: (valid: bool, errors: list[str])
    """
    errors = []
    try:
        for err in validator.iter_errors(payload):
            errors.append(f"{'.'.join(str(p) for p in err.path)}: {err.message}")
    except Exception as e:
        return False, [str(e)]

    return (len(errors) == 0), errors
