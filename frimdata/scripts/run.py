#!/usr/bin/env python3
"""Frimdata command line. Claude calls this from the Frimdata skill.

Commands:
  check                         Report which libraries this sandbox has.
  load FILE [--sheet NAME]      Load a CSV/XLSX/SAV file and show the Variable View.
  varview [--dataset NAME]      Show the Variable View of a loaded dataset again.
  set VAR [options]             Change a variable's label, measure, value labels or missing values.
  codebook --out PATH           Save the codebook (variable settings + change log) as a file.
"""

from __future__ import annotations

import argparse
import importlib
import json
import os
import platform
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from frimdata import __version__  # noqa: E402

TAG = f"[Frimdata {__version__}]"


def _fail(msg: str) -> None:
    print(f"{TAG} ERROR: {msg}")
    sys.exit(1)


# --- check ------------------------------------------------------------------

LIBS = [
    ("pandas", "pandas", "required"),
    ("numpy", "numpy", "required"),
    ("openpyxl", "openpyxl", "Excel files"),
    ("pyreadstat", "pyreadstat", ".sav files (optional: built-in reader used if missing)"),
    ("scipy", "scipy", "statistics (phase 1)"),
    ("statsmodels", "statsmodels", "regression, ANOVA (phase 1-2)"),
    ("matplotlib", "matplotlib", "charts (phase 1)"),
    ("docx", "python-docx", "Word reports (phase 3)"),
    ("pingouin", "pingouin", "optional extra statistics"),
]


def cmd_check(args) -> None:
    results = {"frimdata": __version__, "python": platform.python_version(), "libraries": {}}
    print(f"{TAG} Environment check\n")
    print(f"Python {results['python']} on {platform.system()}\n")
    print("| Library | Version | Used for |")
    print("|---|---|---|")
    for module, pkg, use in LIBS:
        try:
            mod = importlib.import_module(module)
            ver = getattr(mod, "__version__", "installed")
        except Exception:  # noqa: BLE001
            ver = None
        results["libraries"][pkg] = ver
        print(f"| {pkg} | {ver or '**missing**'} | {use} |")

    # Can missing packages be installed here?
    missing = [pkg for pkg, ver in results["libraries"].items() if ver is None]
    pip_ok = None
    if missing and not args.no_network:
        try:
            r = subprocess.run(
                [sys.executable, "-m", "pip", "download", "--no-deps", "-q", "-d",
                 os.path.join(os.path.expanduser("~"), ".frimdata_pipcheck"), "six"],
                capture_output=True, timeout=45, text=True,
            )
            pip_ok = r.returncode == 0
        except Exception:  # noqa: BLE001
            pip_ok = False
    results["pip_install_possible"] = pip_ok
    print()
    if not missing:
        print("All libraries are available.")
    elif pip_ok:
        print(f"Missing: {', '.join(missing)}. Installing packages with pip works here.")
    elif pip_ok is False:
        print(f"Missing: {', '.join(missing)}. Installing packages with pip does NOT work here.")

    # Built-in .sav reader self-test.
    sample = os.path.join(os.path.dirname(HERE), "assets", "selftest.sav")
    try:
        from frimdata.savreader import read_sav
        df, meta, _ = read_sav(sample)
        ok = len(df) == 5 and meta[0]["label"] == "Participant ID"
    except Exception as exc:  # noqa: BLE001
        ok = False
        print(f"Built-in .sav reader error: {exc}")
    results["builtin_sav_reader"] = ok
    print(f"Built-in .sav reader self-test: {'passed' if ok else 'FAILED'}")
    print("\nResult (JSON):")
    print(json.dumps(results, indent=2))


# --- load / varview -----------------------------------------------------------

def _print_dataset(ds: dict, folder: str | None = None) -> None:
    from frimdata import metadata

    src = ds["source"]
    df = ds["df"]
    print(f"{TAG} Dataset `{ds['name']}`\n")
    details = [f"File: {src['file']} ({src['format'].upper()})",
               f"Cases: {len(df)}", f"Variables: {len(ds['variables'])}"]
    for key, label in (("sheet", "Sheet"), ("encoding", "Encoding"), ("delimiter", "Delimiter"),
                       ("decimal", "Decimal mark"), ("reader", ".sav reader"), ("file_label", "File label")):
        if src.get(key):
            details.append(f"{label}: {src[key]}")
    print(" · ".join(details))
    print("\n**Variable View**\n")
    print(metadata.variable_view(ds["variables"]))
    if ds.get("warnings"):
        print("\n**Things to check**\n")
        for w in ds["warnings"]:
            print(f"- {w}")
    if folder:
        print(f"\n(Working copy saved in {folder})")


def cmd_load(args) -> None:
    from frimdata import loader, workspace

    try:
        ds = loader.load(args.file, sheet=args.sheet, sav_reader=args.sav_reader)
    except loader.LoadError as exc:
        _fail(str(exc))
    ds["name"] = args.name or workspace.dataset_name(args.file)
    ds["changes"] = []
    folder = workspace.save(ds, args.workdir)
    _print_dataset(ds, folder)


def cmd_varview(args) -> None:
    from frimdata import workspace

    try:
        ds = workspace.open_dataset(args.dataset, args.workdir)
    except FileNotFoundError as exc:
        _fail(str(exc))
    _print_dataset(ds)


# --- set --------------------------------------------------------------------

def _parse_value(text: str, numeric: bool):
    text = text.strip()
    if numeric:
        try:
            v = float(text)
            return int(v) if v.is_integer() else v
        except ValueError:
            _fail(f"'{text}' is not a number, but this variable is numeric.")
    return text


def cmd_set(args) -> None:
    from frimdata import metadata, workspace

    try:
        ds = workspace.open_dataset(args.dataset, args.workdir)
    except FileNotFoundError as exc:
        _fail(str(exc))
    var = next((v for v in ds["variables"] if v["name"].lower() == args.var.lower()), None)
    if var is None:
        _fail(f"No variable called '{args.var}'.")
    numeric = var["type"] == "numeric"
    changes = []

    if args.label is not None:
        var["label"] = args.label or None
        changes.append(f"label = '{args.label}'")
    if args.measure:
        var["measure"], var["measure_source"] = args.measure, "user"
        changes.append(f"measure = {args.measure}")
    if args.value_labels is not None:
        pairs = []
        for item in filter(None, (p.strip() for p in args.value_labels.split(";"))):
            if "=" not in item:
                _fail(f"Value label '{item}' must look like code=label.")
            code, lab = item.split("=", 1)
            pairs.append([_parse_value(code, numeric), lab.strip()])
        var["value_labels"] = pairs
        changes.append(f"value labels = {args.value_labels or 'none'}")
    if args.missing is not None or args.missing_range is not None:
        miss = var.get("missing") or {"values": [], "range": None}
        if args.missing is not None:
            miss["values"] = [_parse_value(x, numeric) for x in args.missing.split(",") if x.strip()]
        if args.missing_range is not None:
            if not numeric:
                _fail("Missing-value ranges only work for numeric variables.")
            if args.missing_range.strip().lower() in ("", "none"):
                miss["range"] = None
            else:
                lo, hi = (x.strip().lower() for x in args.missing_range.split(":"))
                miss["range"] = [float("-inf") if lo in ("lowest", "lo") else float(lo),
                                 float("inf") if hi in ("highest", "hi") else float(hi)]
        miss["values"] = miss["values"][:3]
        var["missing"] = miss
        changes.append(f"missing = {metadata._fmt_missing(miss)}")
    if not changes:
        _fail("Nothing to change. Use --label, --measure, --value-labels, --missing or --missing-range.")

    workspace.log_change(ds, f"{var['name']}: " + "; ".join(changes))
    ds["warnings"] = metadata.find_warnings(ds["df"], ds["variables"])
    workspace.save(ds, args.workdir)
    print(f"{TAG} Updated `{var['name']}`: " + "; ".join(changes) + "\n")
    print(metadata.variable_view([var]))


# --- codebook -----------------------------------------------------------------

def cmd_codebook(args) -> None:
    from frimdata import workspace

    try:
        ds = workspace.open_dataset(args.dataset, args.workdir)
    except FileNotFoundError as exc:
        _fail(str(exc))
    out = args.out
    if os.path.isdir(out):
        out = os.path.join(out, f"{ds['name']}.frimdata.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(workspace._json_safe(workspace.codebook(ds)), fh, indent=2, ensure_ascii=False, default=str)
    print(f"{TAG} Codebook saved: {out}")


def main(argv=None) -> None:
    from frimdata.workspace import DEFAULT_WORKDIR

    p = argparse.ArgumentParser(prog="run.py", description="Frimdata command line")
    p.add_argument("--workdir", default=DEFAULT_WORKDIR, help="Folder for working copies")
    sub = p.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("check")
    c.add_argument("--no-network", action="store_true")
    c.set_defaults(func=cmd_check)

    c = sub.add_parser("load")
    c.add_argument("file")
    c.add_argument("--sheet")
    c.add_argument("--name", help="Dataset name (default: file name)")
    c.add_argument("--sav-reader", choices=["auto", "pyreadstat", "builtin"], default="auto")
    c.set_defaults(func=cmd_load)

    c = sub.add_parser("varview")
    c.add_argument("--dataset")
    c.set_defaults(func=cmd_varview)

    c = sub.add_parser("set")
    c.add_argument("var")
    c.add_argument("--dataset")
    c.add_argument("--label")
    c.add_argument("--measure", choices=["nominal", "ordinal", "scale"])
    c.add_argument("--value-labels", help='e.g. "1=Male;2=Female" (empty string removes them)')
    c.add_argument("--missing", help='Discrete missing values, e.g. "99,-9" (max 3; empty removes)')
    c.add_argument("--missing-range", help='e.g. "90:99" or "lowest:-1"; "none" removes')
    c.set_defaults(func=cmd_set)

    c = sub.add_parser("codebook")
    c.add_argument("--dataset")
    c.add_argument("--out", required=True, help="File or folder to save to")
    c.set_defaults(func=cmd_codebook)

    args = p.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
