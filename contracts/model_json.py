"""Repair model-authored JSON syntax; callers still validate their own schema."""
import json
import re

from json_repair import repair_json

from contracts.data_plan import unique_object


def parse_model_json(text):
    try:
        return json.loads(text, object_pairs_hook=unique_object)
    except json.JSONDecodeError as original:
        start = re.search(r'(?m)^[ \t]*(?=\{|\[|```)', text)
        if start is None:
            raise
        candidate = text[start.end():]
        fenced = re.fullmatch(r'```(?:json)?[ \t]*\r?\n(.*?)\r?\n[ \t]*```',
                              candidate, re.DOTALL | re.IGNORECASE)
        if fenced:
            candidate = fenced[1]
        try:
            return json.loads(candidate, object_pairs_hook=unique_object)
        except json.JSONDecodeError:
            pass
        # Detect duplicate keys in complete source objects before repair can collapse them.
        try:
            json.JSONDecoder(object_pairs_hook=unique_object).raw_decode(candidate)
        except json.JSONDecodeError:
            pass
        repaired = repair_json(candidate, return_objects=True, strict=True)
        if not isinstance(repaired, (dict, list)):
            raise original
        return repaired
