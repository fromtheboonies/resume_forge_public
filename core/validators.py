from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Iterable, Mapping, Optional


class ValidationError(Exception):
    pass


def _is_list_of_str(value: Any) -> bool:
    return isinstance(value, list) and all(isinstance(x, str) for x in value)


def _load_if_path(path_or_dict: Any) -> Dict[str, Any]:
    if isinstance(path_or_dict, (str, Path)):
        p = Path(path_or_dict)
        data = json.loads(p.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValidationError("Top-level JSON must be an object")
        return data
    if isinstance(path_or_dict, Mapping):
        return dict(path_or_dict)
    raise ValidationError("Expected a path to JSON file or a dict")


def validate_textpack(path_or_dict: Any) -> None:
    """
    Minimal, permissive validation. Only check types if keys exist.

    - summary: str
    - bullets: list[str]
    - keywords: list[str] or dict
    - meta: object/dict

    Does not enforce required keys. Raises ValidationError on mismatch.
    """
    data = _load_if_path(path_or_dict)

    if "summary" in data and not isinstance(data.get("summary"), str):
        raise ValidationError("Field 'summary' must be a string if present")
    if "bullets" in data and not _is_list_of_str(data.get("bullets")):
        raise ValidationError("Field 'bullets' must be a list of strings if present")
    if "keywords" in data:
        kw = data.get("keywords")
        if not (_is_list_of_str(kw) or isinstance(kw, Mapping)):
            raise ValidationError("Field 'keywords' must be a list[str] or object if present")
    if "meta" in data and not isinstance(data.get("meta"), Mapping):
        raise ValidationError("Field 'meta' must be an object if present")

    # No return on success

