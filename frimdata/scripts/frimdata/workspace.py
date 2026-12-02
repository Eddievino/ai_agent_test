"""Keeps the loaded dataset between commands in a working folder.

Layout: <workdir>/<dataset>/data.pkl and codebook.json; <workdir>/active.txt
names the dataset used when none is given.
"""

from __future__ import annotations

import datetime as dt
import json
import math
import os
import re

import pandas as pd

from . import __version__, metadata

DEFAULT_WORKDIR = os.environ.get("FRIMDATA_WORKDIR", os.path.join(os.getcwd(), "frimdata_work"))


def dataset_name(filename: str) -> str:
    stem = os.path.splitext(os.path.basename(filename))[0]
    return re.sub(r"[^A-Za-z0-9_-]+", "_", stem).strip("_") or "dataset"


def _json_safe(x):
    if isinstance(x, float):
        if math.isnan(x):
            return None
        if math.isinf(x):
            return "inf" if x > 0 else "-inf"
    if isinstance(x, dict):
        return {k: _json_safe(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_json_safe(v) for v in x]
    if hasattr(x, "item"):
        return _json_safe(x.item())
    return x


def _from_json(x):
    if x == "inf":
        return float("inf")
    if x == "-inf":
        return float("-inf")
    if isinstance(x, dict):
        return {k: _from_json(v) for k, v in x.items()}
    if isinstance(x, list):
        return [_from_json(v) for v in x]
    return x


def codebook(ds: dict) -> dict:
    return {
        "frimdata": __version__,
        "dataset": ds["name"],
        "source": ds["source"],
        "n_cases": int(len(ds["df"])),
        "variables": ds["variables"],
        "changes": ds.get("changes", []),
        "warnings": ds.get("warnings", []),
    }


def save(ds: dict, workdir: str = DEFAULT_WORKDIR) -> str:
    folder = os.path.join(workdir, ds["name"])
    os.makedirs(folder, exist_ok=True)
    ds["df"].to_pickle(os.path.join(folder, "data.pkl"))
    with open(os.path.join(folder, "codebook.json"), "w", encoding="utf-8") as fh:
        json.dump(_json_safe(codebook(ds)), fh, indent=2, ensure_ascii=False, default=str)
    with open(os.path.join(workdir, "active.txt"), "w", encoding="utf-8") as fh:
        fh.write(ds["name"])
    return folder


def open_dataset(name: str | None = None, workdir: str = DEFAULT_WORKDIR) -> dict:
    if name is None:
        try:
            with open(os.path.join(workdir, "active.txt"), encoding="utf-8") as fh:
                name = fh.read().strip()
        except FileNotFoundError as exc:
            raise FileNotFoundError("No dataset loaded yet. Run: run.py load <file>") from exc
    folder = os.path.join(workdir, name)
    if not os.path.isdir(folder):
        raise FileNotFoundError(f"No loaded dataset called '{name}'.")
    df = pd.read_pickle(os.path.join(folder, "data.pkl"))
    with open(os.path.join(folder, "codebook.json"), encoding="utf-8") as fh:
        cb = _from_json(json.load(fh))
    return {
        "name": cb["dataset"], "df": df, "variables": cb["variables"],
        "source": cb["source"], "changes": cb.get("changes", []), "warnings": cb.get("warnings", []),
    }


def log_change(ds: dict, text: str) -> None:
    ds.setdefault("changes", []).append(
        {"time": dt.datetime.now().isoformat(timespec="seconds"), "change": text}
    )
    metadata.refresh_counts(ds["df"], ds["variables"])
