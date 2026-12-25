"""Deterministic JSON serialization and schema export for ENTROPY-IR."""

from typing import Any, Dict
import json
import os


def save_deterministic_json(data: Dict[str, Any], filepath: str) -> None:
    """Serializes data to JSON with sorted keys and UTF-8 encoding."""
    os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, sort_keys=True)


def load_deterministic_json(filepath: str) -> Dict[str, Any]:
    with open(filepath, 'r', encoding='utf-8') as f:
        return json.load(f)


WORK_QUANTUM_SCHEMA = {
    "$schema": "http://json-schema.org/draft-07/schema#",
    "title": "WorkQuantum",
    "type": "object",
    "required": ["wq_id", "I", "F", "O", "Gamma"],
    "properties": {
        "wq_id": {"type": "string", "pattern": "^[0-9A-Za-z_.-]*WQ\\.[0-9A-Za-z_.-]+$"},
        "I": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["val_id", "data_type", "bit_width"],
                "properties": {
                    "val_id": {"type": "string"},
                    "data_type": {"type": "string"},
                    "bit_width": {"type": "integer"},
                    "concrete_value": {}
                }
            }
        },
        "F": {"type": "string"},
        "O": {
            "type": "object",
            "required": ["val_id", "data_type", "bit_width"],
            "properties": {
                "val_id": {"type": "string"},
                "data_type": {"type": "string"},
                "bit_width": {"type": "integer"},
                "concrete_value": {}
            }
        },
        "Gamma": {
            "type": "object",
            "required": ["resource_type", "cost", "signature"],
            "properties": {
                "resource_type": {"type": "string"},
                "cost": {"type": "number"},
                "signature": {"type": "string"},
                "execution_order": {"type": "integer"},
                "dependency_depth": {"type": "integer"},
                "constants": {"type": "array"}
            }
        }
    }
}
