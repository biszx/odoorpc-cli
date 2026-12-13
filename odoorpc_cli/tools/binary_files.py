"""Send a local file into a binary field by path instead of by base64 on the command line."""

import base64
import os

FILE_SCHEME = "file://"


def inline_files(field_meta: dict, values: dict) -> None:
    """Replace each `file://` value of a binary field in `values` with that file's base64."""
    for name, value in values.items():
        is_binary = (field_meta.get(name) or {}).get("type") == "binary"
        if is_binary and isinstance(value, str) and value.startswith(FILE_SCHEME):
            path = value.removeprefix(FILE_SCHEME)
            if not os.path.isfile(path):
                raise FileNotFoundError(f"file not found: {path}")
            with open(path, "rb") as fh:
                values[name] = base64.b64encode(fh.read()).decode()
