import json
import math
import os
import subprocess
import sys

import numpy as np
import pandas as pd
import pyreadstat
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "frimdata", "scripts")
SAMPLES = os.path.join(ROOT, "samples")
sys.path.insert(0, SCRIPTS)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from frimdata import loader, metadata  # noqa: E402
from frimdata.savreader import read_sav  # noqa: E402
from make_samples import exam_anxiety, write_sav  # noqa: E402


@pytest.fixture(scope="module")
def sample_df():
    return exam_anxiety()


# --- built-in .sav reader vs pyreadstat ------------------------------------

def _assert_same(path):
    ref = loader._load_sav(path, "pyreadstat")
    got = loader._load_sav(path, "builtin")
    rdf, rmeta, _ = ref
    gdf, gmeta, ginfo = got
    assert ginfo["reader"] == "frimdata built-in"
    assert list(rdf.columns) == list(gdf.columns)
    assert len(rdf) == len(gdf)
    for c in rdf.columns:
        r, g = rdf[c], gdf[c]
        if pd.api.types.is_datetime64_any_dtype(r):
            assert pd.api.types.is_datetime64_any_dtype(g), c
            assert (r.values.astype("datetime64[s]") == g.values.astype("datetime64[s]")).all(), c
        elif pd.api.types.is_numeric_dtype(r):
            np.testing.assert_allclose(r.to_numpy(float), g.to_numpy(float), equal_nan=True, err_msg=c)
        else:
            assert r.fillna("").tolist() == g.fillna("").tolist(), c
        rm, gm = rmeta[c], gmeta[c]
        assert rm["label"] == gm["label"], c
        assert sorted(map(tuple, rm["value_labels"])) == sorted(map(tuple, gm["value_labels"])), c
        assert rm["missing"] == gm["missing"], c
        assert rm["measure"] == gm["measure"], c


@pytest.mark.parametrize("kw", [{}, {"row_compress": True}, {"compress": True}],
                         ids=["uncompressed", "bytecode", "zsav"])
def test_builtin_reader_matches_pyreadstat(tmp_path, sample_df, kw):
    path = tmp_path / ("x.zsav" if kw.get("compress") else "x.sav")
    write_sav(sample_df, str(path), **kw)
    _assert_same(str(path))


def test_sample_sav_file():
    _assert_same(os.path.join(SAMPLES, "exam_anxiety.sav"))


@pytest.mark.parametrize("compress", [False, True])
def test_long_strings_names_and_unicode(tmp_path, compress):
    df = pd.DataFrame({
        "a_very_long_variable_name_here": [1.5, np.nan, -3.25],
        "comment": ["x" * 300 + "end", "kort ü é ß", ""],
        "medium": ["a" * 40, "b" * 8, "Ωmega"],
        "code": [1.0, 2.0, 9.0],
    })
    path = str(tmp_path / "long.sav")
    pyreadstat.write_sav(
        df, path, row_compress=compress,
        column_labels=["Long name", "Comment (very long)", "Medium string", "Code"],
        variable_value_labels={"code": {1: "One", 2: "Two", 9: "Unknown"}},
        missing_ranges={"code": [{"lo": 8, "hi": 9}], "medium": ["b" * 8]},
    )
    _assert_same(path)
    gdf, _, _ = read_sav(path)
    assert gdf["comment"][0] == "x" * 300 + "end"


def test_not_a_sav_file(tmp_path):
    p = tmp_path / "bad.sav"
    p.write_bytes(b"hello world" * 20)
    with pytest.raises(loader.LoadError):
        loader.load(str(p), sav_reader="builtin")


# --- CSV and Excel -----------------------------------------------------------

@pytest.mark.parametrize("name", ["exam_anxiety.csv", "exam_anxiety_eu.csv", "exam_anxiety.xlsx"])
def test_text_and_excel_load_same_values(name, sample_df):
    ds = loader.load(os.path.join(SAMPLES, name))
    df = ds["df"]
    assert len(df) == 200 and len(df.columns) == 13
    for c in ["age", "anx1", "study_hours", "exam_score"]:
        np.testing.assert_allclose(df[c].to_numpy(float), sample_df[c].to_numpy(float), equal_nan=True)
    types = {v["name"]: v["type"] for v in ds["variables"]}
    assert types["group"] == "string" and types["test_date"] == "date" and types["age"] == "numeric"
    measures = {v["name"]: v["measure"] for v in ds["variables"]}
    assert measures["id"] == "nominal"
    assert measures["gender"] == "nominal"
    assert measures["anx1"] == "ordinal"
    assert measures["exam_score"] == "scale"
    assert any("99" in w and "age" in w for w in ds["warnings"])


def test_eu_csv_details():
    ds = loader.load(os.path.join(SAMPLES, "exam_anxiety_eu.csv"))
    assert ds["source"]["delimiter"] == "semicolon"
    assert ds["source"]["decimal"] == "comma"


def test_latin1_csv_and_text_numbers(tmp_path):
    p = tmp_path / "latin.csv"
    p.write_bytes("name;score;note\nJosé;1;12\nZoë;2;7\nAnn;3;x\nBo;4;9\nCy;5;10\n".encode("cp1252"))
    ds = loader.load(str(p))
    assert ds["df"]["name"].tolist()[:2] == ["José", "Zoë"]
    assert any("numbers stored as text" in w for w in ds["warnings"])


def test_unsupported_extension(tmp_path):
    p = tmp_path / "x.ods"
    p.write_text("x")
    with pytest.raises(loader.LoadError, match="CSV, Excel"):
        loader.load(str(p))


# --- missing values and Variable View -----------------------------------------

def test_missing_values_applied():
    var = {"type": "numeric", "missing": {"values": [99], "range": [-math.inf, -1]}}
    s = pd.Series([1, 99, -5, 3, np.nan])
    assert metadata.analysis_series(s, var).notna().tolist() == [True, False, False, True, False]
    svar = {"type": "string", "missing": {"values": ["NA"], "range": None}}
    s = pd.Series(["a", "NA", " ", None])
    assert metadata.analysis_series(s, svar).notna().tolist() == [True, False, False, False]


def test_variable_view_marks_guessed():
    ds = loader.load(os.path.join(SAMPLES, "exam_anxiety.csv"))
    text = metadata.variable_view(ds["variables"])
    assert "Scale*" in text and "guessed" in text


# --- command line ---------------------------------------------------------------

def run(*args, workdir):
    r = subprocess.run([sys.executable, os.path.join(SCRIPTS, "run.py"), "--workdir", str(workdir), *args],
                       capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def test_cli_load_set_codebook(tmp_path):
    code, out = run("load", os.path.join(SAMPLES, "exam_anxiety.csv"), workdir=tmp_path)
    assert code == 0 and "Variable View" in out and "[Frimdata" in out
    code, out = run("set", "age", "--missing", "99", "--label", "Age in years", workdir=tmp_path)
    assert code == 0, out
    assert "| 194 | 6 |" in out
    code, out = run("set", "gender", "--value-labels", "1=Male;2=Female", "--measure", "nominal",
                    workdir=tmp_path)
    assert code == 0 and "1=Male; 2=Female" in out
    code, out = run("varview", workdir=tmp_path)
    assert code == 0 and "Age in years" in out and "may be a missing-value code" not in out
    cb_path = tmp_path / "cb.json"
    code, out = run("codebook", "--out", str(cb_path), workdir=tmp_path)
    assert code == 0
    cb = json.loads(cb_path.read_text())
    assert cb["n_cases"] == 200 and len(cb["changes"]) == 2
    age = next(v for v in cb["variables"] if v["name"] == "age")
    assert age["missing"]["values"] == [99] and age["measure_source"] == "guessed"


def test_cli_errors(tmp_path):
    code, out = run("varview", workdir=tmp_path)
    assert code == 1 and "No dataset loaded" in out
    run("load", os.path.join(SAMPLES, "exam_anxiety.csv"), workdir=tmp_path)
    code, out = run("set", "nope", "--measure", "scale", workdir=tmp_path)
    assert code == 1 and "No variable called" in out


def test_cli_check():
    r = subprocess.run([sys.executable, os.path.join(SCRIPTS, "run.py"), "check", "--no-network"],
                       capture_output=True, text=True)
    assert r.returncode == 0
    assert "self-test: passed" in r.stdout
