"""--direction auto: forward only when vc_render_tifxyz recorded that the layers grow toward the scroll centre."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

# Load the module by path: it needs only the standard library, unlike the package it lives in.
_PATH = Path(__file__).resolve().parents[2] / "src" / "vesuvius" / "ink_detection" / "inference" / "layer_order.py"
_SPEC = importlib.util.spec_from_file_location("layer_order", _PATH)
layer_order = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(layer_order)


def _zarr(tmp_path: Path, name: str, attrs: dict | None, version: int = 2) -> Path:
    path = tmp_path / name
    path.mkdir()
    if version == 2:
        (path / ".zgroup").write_text('{"zarr_format": 2}')
        if attrs is not None:
            (path / ".zattrs").write_text(json.dumps(attrs))
    else:
        (path / "zarr.json").write_text(json.dumps({"zarr_format": 3, "node_type": "group", "attributes": attrs or {}}))
    return path


def test_auto_runs_forward_only_for_renders_recorded_toward_the_centre(tmp_path):
    toward = _zarr(tmp_path, "toward.zarr", {"flip_normals": True, "layer_order": "toward_scroll_centre"})
    toward_v3 = _zarr(tmp_path, "toward_v3.zarr", {"layer_order": "toward_scroll_centre"}, version=3)
    assert layer_order.run_directions("auto", toward) == ("forward",)
    assert layer_order.run_directions("auto", str(toward_v3)) == ("forward",)


def test_auto_falls_back_to_both_without_a_recorded_order(tmp_path):
    manual = _zarr(tmp_path, "manual.zarr", {"flip_normals": True})
    bare = _zarr(tmp_path, "bare.zarr", None)
    broken = _zarr(tmp_path, "broken.zarr", None)
    (broken / ".zattrs").write_text("{not json")
    for path in (manual, bare, broken, tmp_path / "missing.zarr", None):
        assert layer_order.run_directions("auto", path) == ("forward", "reverse")


def test_explicit_directions_ignore_the_record(tmp_path):
    toward = _zarr(tmp_path, "toward.zarr", {"layer_order": "toward_scroll_centre"})
    assert layer_order.run_directions("forward", toward) == ("forward",)
    assert layer_order.run_directions("reverse", toward) == ("reverse",)
    assert layer_order.run_directions("both", toward) == ("forward", "reverse")
