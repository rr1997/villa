"""The layer order vc_render_tifxyz records in a surface volume's attributes, and the inference directions it implies.

`vc_render_tifxyz --auto-flip-normals` writes ``layer_order: "toward_scroll_centre"`` into the zarr's attributes when
it established that the layer numbers grow toward the scroll centre, the order of the published surface volumes and
the training labels. For such a render the stored ("forward") order is the one the ink models expect, so
``--direction auto`` runs only that; for any other input it falls back to both orders.
"""

from __future__ import annotations

import json
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import urlopen

TOWARD_CENTRE = "toward_scroll_centre"


def _read_text(zarr_path: str | Path, name: str) -> str | None:
    location = str(zarr_path)
    if urlparse(location).scheme in ("http", "https"):
        try:
            with urlopen(f"{location.rstrip('/')}/{name}", timeout=30) as response:
                return response.read().decode("utf-8")
        except (OSError, ValueError):
            return None
    path = Path(location) / name
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None


def recorded_layer_order(zarr_path: str | Path) -> str | None:
    """The ``layer_order`` attribute of a zarr v2 (``.zattrs``) or v3 (``zarr.json``) group, or None."""

    for name, key in ((".zattrs", None), ("zarr.json", "attributes")):
        text = _read_text(zarr_path, name)
        if text is None:
            continue
        try:
            data = json.loads(text)
        except ValueError:
            continue
        attributes = data.get(key) if key else data
        if isinstance(attributes, dict) and isinstance(attributes.get("layer_order"), str):
            return attributes["layer_order"]
    return None


def run_directions(requested: str, zarr_path: str | Path | None = None) -> tuple[str, ...]:
    """Concrete ordered runs for a --direction value; ``auto`` reads the input's recorded layer order."""

    if requested == "both":
        return ("forward", "reverse")
    if requested != "auto":
        return (requested,)
    if zarr_path is not None and recorded_layer_order(zarr_path) == TOWARD_CENTRE:
        return ("forward",)
    return ("forward", "reverse")
