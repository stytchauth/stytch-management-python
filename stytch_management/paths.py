#!/usr/bin/env python3

import urllib.parse
from enum import Enum
from typing import Any

from stytch_management.errors import ClientError

_MAX_DECODE_LAYERS = 5
_DELIMITERS = ("/", "\\", "?", "#")


def encode_path_param(value: Any) -> str:
    if isinstance(value, Enum):
        value = value.value
    value = str(value)
    if value in ("", ".", ".."):
        raise ClientError(
            "INVALID_PATH_PARAMETER", f"Invalid path parameter: {value!r}"
        )
    return urllib.parse.quote(value, safe="")


def validate_path(path: str) -> None:
    """Rejects paths that would not route to the intended endpoint."""
    if any(d in path for d in ("\\", "?", "#")):
        raise ClientError("INVALID_PATH", f"Invalid request path: {path!r}")
    for segment in path.split("/"):
        if not _is_valid_segment(segment):
            raise ClientError("INVALID_PATH", f"Invalid request path: {path!r}")


def _is_valid_segment(segment: str) -> bool:
    layer = segment
    for _ in range(_MAX_DECODE_LAYERS):
        if layer in (".", "..") or any(d in layer for d in _DELIMITERS):
            return False
        decoded = urllib.parse.unquote(layer)
        if decoded == layer:
            return True
        layer = decoded
    return False
