"""Variable metadata: types, measurement levels, missing values, warnings,
and the Variable View."""

from __future__ import annotations

import re

import numpy as np
import pandas as pd

LEVELS = ("nominal", "ordinal", "scale")
SUSPECT_CODES = (99, 999, 9999, 99999, -1, -9, -99, -999, -9999)
ORDINAL_WORDS = re.compile(
    r"(agree|disagree|never|rarely|seldom|sometimes|often|always|usually|very|poor|fair|good|"
    r"excellent|\blow|medium|\bhigh|satisf|likely|strongly|much|little|\bnone\b|mild|"
    r"moderate|severe|least|most|\bless\b|\bmore\b|worse|better|important)",
    re.I,
)


def var_type(s: pd.Series) -> str:
    if pd.api.types.is_bool_dtype(s) or pd.api.types.is_numeric_dtype(s):
        return "numeric"
    if pd.api.types.is_datetime64_any_dtype(s):
        return "date"
    return "string"


def missing_mask(s: pd.Series, var: dict) -> pd.Series:
    mask = s.isna()
    miss = var.get("missing") or {}
    values = miss.get("values") or []
    if var["type"] == "string":
        st = s.astype(str).str.strip()
        mask |= st.eq("")
        if values:
            mask |= st.isin([str(v).strip() for v in values])
    elif var["type"] == "numeric":
        if values:
            mask |= s.isin(values)
        rng = miss.get("range")
        if rng:
            mask |= (s >= rng[0]) & (s <= rng[1])
    return mask


def analysis_series(s: pd.Series, var: dict) -> pd.Series:
    """Series with user-missing values set to NaN (what analyses use)."""
    return s.mask(missing_mask(s, var))


def analysis_frame(df: pd.DataFrame, variables: list[dict]) -> pd.DataFrame:
    out = df.copy()
    for v in variables:
        out[v["name"]] = analysis_series(df[v["name"]], v)
    return out


ID_NAME = re.compile(r"^(id|.*_id|id_.*|.*ID|respondent|participant|case|caseno|subject)$", re.I)


def guess_measure(s: pd.Series, vtype: str, value_labels, name: str = "") -> str:
    if vtype in ("numeric", "string") and ID_NAME.match(name) and s.dropna().is_unique:
        return "nominal"
    if vtype == "string":
        return "nominal"
    if vtype == "date":
        return "scale"
    vals = s.dropna()
    if vals.empty:
        return "nominal"
    u = vals.nunique()
    is_int = bool(np.all(np.mod(vals.to_numpy(dtype=float), 1) == 0))
    if value_labels:
        if u <= 2:
            return "nominal"
        text = " ".join(str(lab) for _, lab in value_labels)
        return "ordinal" if ORDINAL_WORDS.search(text) else "nominal"
    if is_int and u <= 2:
        return "nominal"
    if is_int and u <= 7:
        return "ordinal"
    return "scale"


def build_variables(df: pd.DataFrame, file_meta: dict[str, dict] | None = None) -> list[dict]:
    """Create variable records. file_meta (from .sav files) may give
    label, value_labels, missing, measure and format for each column."""
    file_meta = file_meta or {}
    variables = []
    for name in df.columns:
        s = df[name]
        fm = file_meta.get(name, {})
        vtype = var_type(s)
        if fm.get("is_date"):
            vtype = "date"
        var = dict(
            name=str(name),
            label=fm.get("label") or None,
            type=vtype,
            measure=None,
            measure_source=None,
            value_labels=fm.get("value_labels") or [],
            missing=fm.get("missing") or {"values": [], "range": None},
            format=fm.get("format"),
        )
        measure = fm.get("measure")
        if measure in LEVELS:
            var["measure"], var["measure_source"] = measure, "file"
        else:
            valid = analysis_series(s, var)
            var["measure"], var["measure_source"] = guess_measure(valid, vtype, var["value_labels"], var["name"]), "guessed"
        variables.append(var)
    refresh_counts(df, variables)
    return variables


def refresh_counts(df: pd.DataFrame, variables: list[dict]) -> None:
    for v in variables:
        a = analysis_series(df[v["name"]], v)
        v["n_valid"] = int(a.notna().sum())
        v["n_missing"] = int(a.isna().sum())
        v["n_unique"] = int(a.nunique(dropna=True))


def find_warnings(df: pd.DataFrame, variables: list[dict]) -> list[str]:
    warnings = []
    names = [v["name"] for v in variables]
    for v in variables:
        name = v["name"]
        s = df[name]
        a = analysis_series(s, v)
        if a.notna().sum() == 0:
            warnings.append(f"`{name}` is empty (no valid values).")
            continue
        if v["n_unique"] == 1:
            warnings.append(f"`{name}` has the same value for every case.")
        if v["type"] == "string":
            st = a.dropna().astype(str).str.strip()
            numeric_like = st.str.fullmatch(r"[-+]?\d+([.,]\d+)?").mean()
            if numeric_like >= 0.8:
                warnings.append(
                    f"`{name}` looks like numbers stored as text "
                    f"({numeric_like:.0%} of values are numbers)."
                )
        if v["type"] == "numeric":
            miss = v.get("missing") or {}
            vals = a.dropna()
            for code in SUSPECT_CODES:
                if code in (miss.get("values") or []):
                    continue
                count = int((vals == code).sum())
                if not count:
                    continue
                rest = vals[vals != code]
                if rest.empty:
                    continue
                looks_odd = (code > 0 and code > 3 * max(rest.max(), 1)) or (code < 0 and rest.min() >= 0)
                if looks_odd:
                    warnings.append(
                        f"`{name}` contains the value {code} ({count} cases), which may be a "
                        f"missing-value code. It is currently counted as a real value."
                    )
    for n in names:
        m = re.fullmatch(r"(.+)\.(\d+)", n)
        if m and m.group(1) in names:
            warnings.append(f"Column name `{m.group(1)}` appears more than once; the copy was renamed `{n}`.")
        if n.startswith("Unnamed:"):
            warnings.append(f"Column `{n}` has no header in the file.")
    return warnings


# --- Variable View -------------------------------------------------------

def _fmt_code(c) -> str:
    if isinstance(c, float) and c.is_integer():
        return str(int(c))
    return str(c)


def _fmt_missing(m: dict) -> str:
    parts = [_fmt_code(x) for x in (m or {}).get("values") or []]
    rng = (m or {}).get("range")
    if rng:
        lo = "LOWEST" if rng[0] == float("-inf") else _fmt_code(rng[0])
        hi = "HIGHEST" if rng[1] == float("inf") else _fmt_code(rng[1])
        parts.insert(0, f"{lo} thru {hi}")
    return ", ".join(parts) if parts else "None"


def _fmt_labels(vl, limit: int = 4) -> str:
    if not vl:
        return "None"
    shown = [f"{_fmt_code(c)}={lab}" for c, lab in vl[:limit]]
    if len(vl) > limit:
        shown.append(f"… (+{len(vl) - limit})")
    return "; ".join(shown)


def _cell(text) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ")


def variable_view(variables: list[dict]) -> str:
    header = "| # | Name | Label | Type | Measure | Values | Missing | Valid N | Missing N |"
    rows = [header, "|---|---|---|---|---|---|---|---|---|"]
    for i, v in enumerate(variables, 1):
        measure = v["measure"].capitalize() + ("*" if v["measure_source"] == "guessed" else "")
        rows.append("| " + " | ".join(_cell(x) for x in (
            i, v["name"], v["label"] or "", v["type"].capitalize(), measure,
            _fmt_labels(v["value_labels"]), _fmt_missing(v["missing"]),
            v["n_valid"], v["n_missing"],
        )) + " |")
    text = "\n".join(rows)
    if any(v["measure_source"] == "guessed" for v in variables):
        text += "\n\n\\* Measurement level guessed by Frimdata — please check."
    return text
