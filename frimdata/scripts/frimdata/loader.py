"""Loading CSV, Excel and SPSS files into a Frimdata dataset."""

from __future__ import annotations

import csv
import io as _io
import os
import re

import pandas as pd

from . import metadata

FORMATS = {
    ".csv": "csv", ".txt": "csv", ".tsv": "csv", ".dat": "csv",
    ".xlsx": "xlsx", ".xlsm": "xlsx",
    ".sav": "sav", ".zsav": "sav",
}


class LoadError(Exception):
    pass


def detect_format(path: str) -> str:
    ext = os.path.splitext(path)[1].lower()
    if ext not in FORMATS:
        raise LoadError(
            f"Frimdata can't open '{ext or 'this'}' files. Supported: CSV, Excel (.xlsx) and SPSS (.sav)."
        )
    return FORMATS[ext]


def load(path: str, sheet: str | None = None, sav_reader: str = "auto") -> dict:
    """Load a data file. Returns a dataset dict: df, variables, source, warnings."""
    if not os.path.exists(path):
        raise LoadError(f"File not found: {path}")
    fmt = detect_format(path)
    source = {"file": os.path.basename(path), "path": os.path.abspath(path), "format": fmt}
    file_meta = None

    if fmt == "csv":
        df, details = _load_csv(path)
    elif fmt == "xlsx":
        df, details = _load_xlsx(path, sheet)
    else:
        df, file_meta, details = _load_sav(path, sav_reader)
    notes = details.pop("notes", [])
    source.update(details)

    df.columns = [str(c).strip() for c in df.columns]
    variables = metadata.build_variables(df, file_meta)
    warnings = notes + metadata.find_warnings(df, variables)
    return {"df": df, "variables": variables, "source": source, "warnings": warnings}


# --- CSV -------------------------------------------------------------------

def _decode(raw: bytes) -> tuple[str, str]:
    for enc in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            return raw.decode(enc), enc
        except UnicodeDecodeError:
            continue
    raise LoadError("Could not read the file's text encoding.")


ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}([ T]\d{2}:\d{2}(:\d{2})?)?$")
OTHER_DATE = re.compile(r"^\d{1,2}[/.\-]\d{1,2}[/.\-]\d{2,4}$")


def _load_csv(path: str):
    with open(path, "rb") as fh:
        raw = fh.read()
    if not raw.strip():
        raise LoadError("The file is empty.")
    text, enc = _decode(raw)
    sample = text[:50000]
    if path.lower().endswith(".tsv"):
        sep = "\t"
    else:
        try:
            sep = csv.Sniffer().sniff(sample, delimiters=",;\t|").delimiter
        except csv.Error:
            sep = ","

    best = None
    for dec in (".", ",") if sep != "," else (".",):
        try:
            df = pd.read_csv(_io.StringIO(text), sep=sep, decimal=dec, skipinitialspace=True)
        except Exception as exc:  # noqa: BLE001
            if best is None and dec == ".":
                raise LoadError(f"Could not read the CSV file: {exc}") from exc
            continue
        score = sum(pd.api.types.is_numeric_dtype(df[c]) for c in df.columns)
        if best is None or score > best[0]:
            best = (score, df, dec)
    _, df, dec = best

    notes = []
    for c in df.columns:
        if pd.api.types.is_numeric_dtype(df[c]) or pd.api.types.is_bool_dtype(df[c]):
            continue
        vals = df[c].dropna().astype(str).str.strip()
        if vals.empty:
            continue
        if vals.str.match(ISO_DATE).mean() >= 0.9:
            df[c] = pd.to_datetime(df[c], errors="coerce")
        elif vals.str.match(OTHER_DATE).mean() >= 0.9:
            notes.append(f"`{c}` looks like dates (e.g. '{vals.iloc[0]}') but is kept as text, "
                         f"because day/month order is unclear.")
    df = _bools_to_int(df)
    names = {",": "comma", ";": "semicolon", "\t": "tab", "|": "pipe"}
    return df, {"encoding": "utf-8" if enc == "utf-8-sig" else enc, "delimiter": names.get(sep, sep),
                "decimal": "comma" if dec == "," else "point", "notes": notes}


# --- Excel -----------------------------------------------------------------

def _load_xlsx(path: str, sheet: str | None):
    try:
        import openpyxl
    except ImportError as exc:
        raise LoadError("Reading Excel files needs the 'openpyxl' library.") from exc
    wb = openpyxl.load_workbook(path, read_only=True)
    sheets = wb.sheetnames
    wb.close()
    if sheet is None:
        sheet = sheets[0]
    elif sheet not in sheets:
        raise LoadError(f"Sheet '{sheet}' not found. Sheets in this file: {', '.join(sheets)}")
    df = pd.read_excel(path, sheet_name=sheet, engine="openpyxl")
    df = df.dropna(how="all").dropna(axis=1, how="all")
    df = _bools_to_int(df)
    notes = []
    if len(sheets) > 1:
        notes.append(f"This workbook has {len(sheets)} sheets ({', '.join(sheets)}); loaded '{sheet}'.")
    return df, {"sheet": sheet, "sheets": sheets, "notes": notes}


def _bools_to_int(df: pd.DataFrame) -> pd.DataFrame:
    for c in df.columns:
        if pd.api.types.is_bool_dtype(df[c]):
            df[c] = df[c].astype(int)
    return df


# --- SPSS ------------------------------------------------------------------

def have_pyreadstat() -> bool:
    try:
        import pyreadstat  # noqa: F401
        return True
    except ImportError:
        return False


def _load_sav(path: str, reader: str):
    use_pyreadstat = reader == "pyreadstat" or (reader == "auto" and have_pyreadstat())
    if use_pyreadstat:
        df, file_meta, info = _sav_pyreadstat(path)
        info["reader"] = "pyreadstat"
    else:
        from .savreader import SavError, read_sav
        try:
            df, meta, info = read_sav(path)
        except SavError as exc:
            raise LoadError(str(exc)) from exc
        file_meta = {m["name"]: m for m in meta}
        info["reader"] = "frimdata built-in"
    return df, file_meta, info


def _sav_pyreadstat(path: str):
    import pyreadstat

    df, meta = pyreadstat.read_sav(path, user_missing=True, dates_as_pandas_datetime=True)
    labels = dict(zip(meta.column_names, meta.column_labels))
    ranges = getattr(meta, "missing_ranges", {}) or {}
    file_meta = {}
    for name in meta.column_names:
        vl = meta.variable_value_labels.get(name, {})
        value_labels = [[_clean(k), v] for k, v in vl.items()]
        missing = {"values": [], "range": None}
        for r in ranges.get(name, []):
            lo, hi = r["lo"], r["hi"]
            if lo == hi:
                missing["values"].append(_clean(lo))
            else:
                missing["range"] = [lo, hi]
        measure = (meta.variable_measure or {}).get(name)
        fmt = (meta.original_variable_types or {}).get(name)
        file_meta[name] = dict(
            label=labels.get(name), value_labels=value_labels, missing=missing,
            measure=measure if measure in metadata.LEVELS else None, format=fmt,
            is_date=pd.api.types.is_datetime64_any_dtype(df[name]),
        )
        if df[name].dtype == object:
            df[name] = df[name].map(lambda x: x.rstrip() if isinstance(x, str) else x)
    info = {"encoding": meta.file_encoding, "file_label": meta.file_label or None}
    return df, file_meta, info


def _clean(v):
    if isinstance(v, float) and v.is_integer():
        return int(v)
    return v
