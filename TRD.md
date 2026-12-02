# TRD: Frimdata — technical requirements

| | |
|---|---|
| **Status** | Draft v0.1 |
| **Date** | 2026-12-02 |
| **Covers** | Frimdata 0.1.0 (phase 0, built) and the technical design for phases 1–3 |
| **Companion to** | [PRD.md](PRD.md) — the PRD says *what* Frimdata does; this document says *how* |

---

## 1. Scope and constraints

Frimdata is a **Claude Skill**: a zip holding instructions and Python scripts. Claude runs the scripts in its code-execution sandbox, inside the owner's paid Claude plan. Every technical decision follows from these fixed constraints (from `CLAUDE.md` and the PRD):

| # | Constraint | Technical consequence |
|---|---|---|
| C-1 | No website, server, hosting, accounts or database | No network services. All state is files in the sandbox or files the owner downloads. |
| C-2 | Runs only in Claude's code execution | Pure Python. Only libraries the sandbox has, or ones that can be installed there (§6). |
| C-3 | Owner is the only user; tester version | No auth, no multi-user concurrency, no hardening against hostile input beyond safe file parsing. |
| C-4 | Imports: CSV, XLSX, SPSS .sav | Three loaders. `.sav` must work even without pyreadstat (§4.3). |
| C-5 | No Python/R code view | Scripts print results, not code. |
| C-6 | All statistics come from Frimdata's tested scripts, validated against R | Claude never computes numbers itself. Every statistic has an R reference test (§8). |

## 2. Architecture

```
 Owner ──uploads file──▶ Claude chat
                           │  reads SKILL.md (rules + workflow)
                           ▼
                 python scripts/run.py <command> [options]      ◀── the only entry point
                           │
       ┌───────────────────┼─────────────────────────┐
       ▼                   ▼                         ▼
   loader.py          metadata.py               workspace.py
   (CSV/XLSX/SAV) ──▶ (types, measures,   ──▶   (working copy on disk:
   savreader.py        missing, warnings,         data.pkl + codebook.json,
   (built-in .sav)     Variable View)             active dataset, change log)
                           │
                           ▼  phases 1–3
         descriptives.py · compare.py · relate.py · charts.py · tables.py · report.py
                           │
                           ▼
        stdout: "[Frimdata x.y.z]" header + Markdown tables + JSON result
        files:  charts (PNG), codebook (.frimdata.json), report (.docx) → /mnt/user-data/outputs/
```

**Process model.** Each `run.py` call is a short-lived process. Nothing stays in memory between calls. State passes between calls only through the working folder (§5).

**Separation of duties.**
- *Scripts* do all reading, transforming and computing, and produce every number.
- *Claude* picks the command and its arguments, shows the output, and writes explanations from the JSON. Claude never does arithmetic (PRD R-1, R-6).

## 3. Command-line interface (contract with Claude)

`run.py` is the stable interface that `SKILL.md` documents. Changing it means updating `SKILL.md` in the same commit.

### 3.1 Global rules
- Every output's first line starts with `[Frimdata <version>]`. That tag is how the owner can tell a result came from the scripts (PRD §10).
- On error: print `[Frimdata <version>] ERROR: <plain-language message>` and exit with code 1. No Python tracebacks for expected errors (bad path, unknown variable, bad option value).
- Global option `--workdir PATH`. The default is `$FRIMDATA_WORKDIR`, otherwise `./frimdata_work`.
- Output stays short enough to read in a chat. Large tables are truncated with a note (PRD §10, usage limits).

### 3.2 Commands — phase 0 (built)

| Command | Options | Effect |
|---|---|---|
| `check` | `--no-network` | Library versions, a pip-install probe, and the built-in `.sav` reader self-test. Prints a table plus JSON. |
| `load FILE` | `--sheet`, `--name`, `--sav-reader auto\|pyreadstat\|builtin` | Loads the file, saves a working copy, makes it the active dataset, prints the Variable View and the warnings. |
| `varview` | `--dataset` | Prints the Variable View again. |
| `set VAR` | `--label`, `--measure`, `--value-labels "1=A;2=B"`, `--missing "99,-9"`, `--missing-range "lo:hi"`, `--dataset` | Changes metadata, logs the change, recounts N, prints the updated row. |
| `codebook` | `--out FILE\|DIR`, `--dataset` | Writes `<dataset>.frimdata.json`. |

### 3.3 Commands — planned

| Phase | Commands (names provisional) |
|---|---|
| 1 | `frequencies`, `descriptives`, `crosstabs`, `explore`, `chart`, `ttest-one`, `ttest-ind`, `ttest-paired`, `anova`, `chisq`, `mannwhitney`, `wilcoxon`, `kruskal`, `friedman` |
| 2 | `correlate`, `regress`, `logistic`, `compute`, `recode`, `filter`, `export`, `apply-codebook` |
| 3 | `report` (.docx), `suggest-test` (applies the test-selection rules mechanically) |

Each analysis command takes variable names plus options, for example `ttest-ind exam_score --group gender --levels 1,2`, and follows the output contract in §7.

## 4. Data loading

### 4.1 Format detection
By extension: `.csv .txt .tsv .dat` → CSV; `.xlsx .xlsm` → Excel; `.sav .zsav` → SPSS. Any other extension → a `LoadError` that names the supported formats.

### 4.2 CSV (PRD D-1)
- **Encoding:** try `utf-8-sig`, then `cp1252`, then `latin-1`. Report which one was used.
- **Delimiter:** `csv.Sniffer` over the first 50,000 characters, choosing from `, ; \t |`. `.tsv` is always tab.
- **Decimal mark:** if the delimiter isn't a comma, parse with both `.` and `,` and keep whichever gives more numeric columns.
- **Dates:** a text column where at least 90% of values are ISO dates becomes a date column. Other date-like text (`dd/mm/yyyy`) stays text, with a warning, because day/month order is ambiguous.
- **Booleans** become 0/1 integers.

### 4.3 SPSS .sav / .zsav (PRD D-3)
- **Reader choice:** pyreadstat if it can be imported, otherwise `savreader.py`. The choice is printed in the header (`.sav reader: …`).
- **Built-in reader** (`savreader.py`, pure Python, needs only numpy and pandas). It supports:
  - uncompressed, bytecode-compressed and zlib-compressed (`.zsav`) files, in both byte orders
  - variable labels, value labels, discrete and range user-missing values, and measurement levels
  - long variable names, very long strings and character-encoding records
  - SPSS date formats, converted using the 1582-10-14 epoch
- **Equivalence requirement:** both readers must return identical data and metadata for the same file. A test enforces this (`test_builtin_reader_matches_pyreadstat`).
- **User-missing values are read as values, not as NaN.** Missing handling happens later, in `metadata.missing_mask`, which matches SPSS behaviour and lets the owner change missing codes after loading.

### 4.4 Excel (PRD D-2)
openpyxl through pandas. The first sheet loads by default; `--sheet` picks another. A workbook with several sheets produces a note listing all sheet names. Fully empty rows and columns are dropped. *Gap:* choosing the header row (D-2) is not built yet. Planned as `--header-row N`.

### 4.5 Source safety
- The uploaded file is opened **read-only** and never written to (PRD R-7). All edits go to the working copy.
- Parsing must not run code from the file: no pickle from user files, no Excel macros (openpyxl ignores them), no `eval`.

## 5. Data model and persistence

### 5.1 Dataset (in memory)
```
{ name, df: pandas.DataFrame, variables: [Variable], source: {...}, changes: [Change], warnings: [str] }
```

### 5.2 Variable record
| Field | Type | Notes |
|---|---|---|
| `name` | str | Column name, unique |
| `label` | str \| null | |
| `type` | `numeric` \| `string` \| `date` | |
| `measure` | `nominal` \| `ordinal` \| `scale` | |
| `measure_source` | `file` \| `guessed` \| `user` | Guessed levels show `*` in the Variable View |
| `value_labels` | `[[code, label], …]` | A list, not a dict, so code order and numeric codes survive JSON |
| `missing` | `{values: [≤3], range: [lo, hi] \| null}` | SPSS rules: up to 3 discrete values plus one range (numeric only). ±∞ is stored as `"inf"` / `"-inf"` in JSON |
| `format` | str \| null | SPSS print format, when known |
| `n_valid`, `n_missing`, `n_unique` | int | Recounted after every change |

### 5.3 Missing-value semantics (one definition everywhere)
A value is missing if it is NaN or blank, **or** in `missing.values`, **or** inside `missing.range` (inclusive). Every analysis must get its data through `metadata.analysis_series` / `analysis_frame`, which turn missing values into NaN. No analysis module may apply its own missing-value logic.

### 5.4 Measurement-level guessing (PRD D-4)
Applied in this order:
1. An ID-like name with unique values → nominal.
2. Text → nominal.
3. Date → scale.
4. Has value labels: 2 or fewer distinct values → nominal; label text containing ordinal words ("agree", "often", …) → ordinal; otherwise → nominal.
5. Whole numbers with 2 or fewer distinct values → nominal.
6. Whole numbers with up to 7 distinct values → ordinal.
7. Anything else → scale.

### 5.5 Warnings (PRD D-6)
- empty column
- constant column
- at least 80% of values look like numbers stored as text
- a suspect missing code (99, 999, −1, −9 …) that sits outside the range of the other values
- duplicate or unnamed column headers
- ambiguous dates

### 5.6 Working folder
```
<workdir>/active.txt                 name of the active dataset
<workdir>/<dataset>/data.pkl         DataFrame (pandas pickle; written and read only by Frimdata)
<workdir>/<dataset>/codebook.json    variables, source, changes, warnings
```
- The working folder is temporary and lives only as long as the sandbox does. It must never sit inside a git checkout unless that path is git-ignored (`frimdata_work/` is in `.gitignore`).
- Pickle is acceptable here only because Frimdata itself writes these files in the same session. Frimdata must **never** unpickle a file the user uploaded.

### 5.7 Codebook file (persistence between chats)
`<dataset>.frimdata.json` = `{frimdata, dataset, source, n_cases, variables, changes, warnings}`, where each change is `{time, change}`.
- **Phase 2 adds `apply-codebook`.** It re-applies `variables` and replays `changes` (compute, recode, filter) onto a freshly loaded file, after checking that the variable names and case count match.
- **Phase 2 needs a different change format.** To make changes replayable, each one is logged as a structured command, `{time, command, args}`, as well as text. Phase 0 logs text only.
- **The codebook carries a version.** A newer Frimdata must be able to read older codebooks.

## 6. Runtime environment and dependencies

| Library | Role | Required from |
|---|---|---|
| pandas, numpy | data handling | phase 0 |
| openpyxl | Excel | phase 0 |
| pyreadstat | `.sav` (optional; the built-in reader is the fallback) | phase 0 |
| scipy | tests, distributions | phase 1 |
| statsmodels | ANOVA, regression, logistic, Levene, Tukey | phases 1–2 |
| matplotlib | charts (Agg backend, PNG) | phase 1 |
| python-docx | Word report | phase 3 |
| pingouin | optional cross-check only. Not a required dependency | — |

**Phase 0 sandbox finding (still open).** `check` has run only in a Claude Code cloud container so far:
- Python 3.13
- installed: pandas, numpy, openpyxl, python-docx
- missing: pyreadstat, scipy, statsmodels, matplotlib, pingouin
- pip works

The owner still needs to run `check` in a claude.ai chat with the skill turned on and record the result here. That result decides between two paths:
- If scipy, statsmodels and matplotlib are available, or installable with pip, the phase 1 design stands.
- If they're missing and pip is blocked, phase 1 must either vendor pure-Python distribution functions (t, F, χ², normal) or ask the owner to change plan settings. This is a go/no-go decision before phase 1 starts.

**Install-on-demand.** When a required phase-1+ library is missing and pip works, `run.py` may install it once per sandbox, with a fixed minimum version, and must say that it did. When pip doesn't work, the command fails with a clear message. It never falls back to a home-made estimate.

**Python versions.** Code must run on Python 3.10–3.13. CI covers 3.10 and 3.12; add 3.13 to match the sandbox.

## 7. Output contract (phases 1–3)

Each analysis command prints three parts, in this order:
1. **Header:** `[Frimdata x.y.z] <Analysis name>`, the dataset, and the active filter.
2. **Tables:** SPSS-style Markdown tables (PRD O-1), with lettered footnotes such as `a. Levene's test significant; equal variances not assumed`. Formatting rules:
   - p-values: 3 decimals, shown as `< .001` when smaller
   - test statistics: 2–3 decimals
   - effect sizes: 2–3 decimals
   - display rounding happens only in `tables.py`
3. **JSON result** inside a fenced block:
   ```json
   { "frimdata": "0.2.0", "analysis": "ttest_ind", "dataset": "...", "settings": {...},
     "n": {...}, "results": {...}, "assumptions": [...], "warnings": [...],
     "apa": "An independent-samples t-test showed ...", "charts": ["/mnt/user-data/outputs/....png"] }
   ```
   - The JSON holds **full-precision** numbers. Claude copies numbers from the `apa` sentence or the tables, never from its own rounding (PRD R-6).
   - `settings` records everything needed to repeat the analysis (PRD O-6).
   - `assumptions` lists each check with its test, statistic, p and verdict, plus the alternative that ran or is suggested (PRD R-4).
   - `warnings` covers small samples and very unequal groups (PRD R-8).

**Charts** (PRD O-2): matplotlib with the Agg backend. One shared Frimdata style lives in `charts.py`. Charts are saved as PNG at 150 dpi to the outputs folder, and the file path is printed.

**Word report** (PRD O-5): python-docx builds the report from the JSON results saved during the session (`<workdir>/<dataset>/results/*.json`), not from chat text.

## 8. Correctness and validation against R

This is the core quality requirement (C-6, PRD §8: match R to 6 significant digits).

### 8.1 Reference results
- `tests/reference/r/*.R`: one R script per analysis family, run on the sample datasets in `samples/` plus purpose-built edge-case files.
- Each script writes `tests/reference/<analysis>__<dataset>__<case>.json` with the R version and package versions recorded in the file.
- The reference JSON files are **committed**. CI compares against the committed files and does not need R installed.
- The owner, or a manual CI job with `r-lib/actions/setup-r`, regenerates the references when cases are added.

### 8.2 R functions used as reference

| Frimdata | R reference |
|---|---|
| Descriptives, skew/kurtosis (SPSS type) | base R plus `e1071::skewness(type = 2)` / `kurtosis(type = 2)` |
| t-tests, Welch | `t.test`, `car::leveneTest(center = mean)` (SPSS-style Levene) |
| Cohen's d | `effectsize::cohens_d` |
| One-way ANOVA, post-hoc | `aov`, `TukeyHSD`, `pairwise.t.test(p.adjust = "bonferroni")`, `rstatix::games_howell_test` |
| Chi-square, Fisher, Cramér's V | `chisq.test(correct = FALSE)` (Yates reported separately for 2×2), `fisher.test`, `effectsize::cramers_v(adjust = FALSE)` |
| Non-parametric | `wilcox.test(exact = FALSE, correct = TRUE)`, `kruskal.test`, `friedman.test` |
| Correlation | `cor.test` (Pearson with Fisher-z CI, Spearman) |
| Linear regression | `lm`, `confint`, `car::vif`, `car::durbinWatsonTest` |
| Logistic regression | `glm(family = binomial)`, Nagelkerke R² from log-likelihoods, `ResourceSelection::hoslem.test(g = 10)` |

Where SPSS and R defaults differ (Levene centre, skewness type, tie corrections, Hosmer-Lemeshow grouping), Frimdata follows **SPSS's convention**, and the R script sets the matching option. Each such choice is listed in `reference/methods.md` inside the skill.

### 8.3 Tolerance
A computed value `x` passes against reference `r` when `|x − r| ≤ 1e-6 · max(|r|, 1e-12)` (6 significant digits).
- p-values below `1e-12` only need to agree that they are below `1e-12`.
- Integers (N, df, counts) must match exactly.

### 8.4 Required test cases per analysis
For each analysis, test:
- the normal case
- missing values, both system-missing and user-missing codes
- unequal group sizes
- ties (for the rank tests)
- the smallest allowed sample size
- a constant variable or a zero-variance group (must produce a clear error or warning, not NaN output)
- a variable given by its label and by its name

### 8.5 Other tests (exist now)
- `.sav` built-in reader against pyreadstat: identical data and metadata across compression modes, long strings and names, and Unicode.
- CSV against XLSX against SAV: the same sample data in each format loads to the same values.
- European CSV (semicolon delimiter, decimal comma) and latin-1 encoding.
- CLI round trip: `load → set → codebook`, plus error messages and `check`.

## 9. Build, packaging and CI

- **Build:** `python tools/build_skill.py` → `dist/frimdata.zip`. The zip contains only `frimdata/`: `SKILL.md`, `scripts/`, `assets/`, and `reference/` once that exists. Tests, samples and R scripts stay in the repo (PRD §7).
- **Size:** the zip must stay under 1 MB. CI fails the build above that.
- **CI** (`.github/workflows/tests.yml`) runs on every push and pull request:
  - `pytest` on Python 3.10 and 3.12 (add 3.13)
  - then a zip build
  - To add: the size check, and running the test suite once without pyreadstat installed, so the fallback path is tested on its own.
- **Versioning:** `frimdata/scripts/frimdata/__init__.py:__version__`. Bump the minor version per phase (0.1 = phase 0, 0.2 = phase 1, …). The version appears in every output tag and in every codebook.
- **Release:** tag `vX.Y.Z` and attach `frimdata.zip` to a GitHub release, so the owner can download it without building.

## 10. Planned module layout

The PRD's §7 tree is the target. Phase 0 names map to it as follows:

| PRD module | Phase 0 file | Plan |
|---|---|---|
| `io.py` | `loader.py`, `savreader.py`, `workspace.py` | Keep the names. Add `export.py` (CSV/XLSX/SAV writing, PRD E-6) in phase 2 |
| `metadata.py` | `metadata.py` | As is |
| `transform.py` | — | Phase 2: compute, recode, filter, structured change log |
| `descriptives.py`, `compare.py` | — | Phase 1 |
| `relate.py` | — | Phase 2 |
| `charts.py`, `tables.py` | `metadata.variable_view` (Markdown table) | Phase 1. Move all table rendering into `tables.py` |
| `report.py` | — | Phase 3 |

**Rules for analysis modules:**
- Pure functions: `(analysis_frame, variable records, settings) → result dict`.
- No printing and no file I/O. `run.py` handles both.
- Every function is unit-testable against R references without going through the CLI.

**SAV export (E-6).** Use pyreadstat when it's available. Without pyreadstat, offer CSV + codebook only, unless a built-in `.sav` writer is added. Decide this after the sandbox check (§6).

## 11. Performance

| Target (PRD §8) | Design measure |
|---|---|
| Load 50k rows plus a standard analysis in under 30 s | The built-in `.sav` reader must decode 50k × 100 within 10 s. If not, vectorise bytecode decompression with numpy. Pickle keeps reloads between commands under 1 s. |
| ~100k rows × 100 columns maximum | Over that, warn on load. Above 1M cells, refuse and suggest filtering or sampling outside Claude. |
| Short output | Frequencies limited to 50 rows. Crosstabs above 20×20 summarised. Correlation matrices above 15 variables written to a file instead of printed. |

Add a benchmark test (marked `slow`, skipped by default) that loads a generated 50k × 100 `.sav` file.

## 12. Privacy and security

- **No data leaves the sandbox.** Frimdata makes no network calls apart from these two, and neither sends user data:
  - the `check` pip probe, which downloads the public package `six` into `~/.frimdata_pipcheck` and can be turned off with `--no-network`
  - install-on-demand (§6)
- **No telemetry.**
- **Safe parsing:** the `.sav` reader checks record lengths and fails with `SavError` on a truncated or invalid file, never reading past the buffer (built). Required, not yet built: limit each zlib block's output to the uncompressed size its trailer declares, so a malformed `.zsav` can't exhaust memory.
- **No secrets.** The skill needs no API keys.

## 13. Known gaps in 0.1.0

| Gap | Planned in |
|---|---|
| Choosing the header row in Excel (D-2) | Phase 1 |
| Re-applying a codebook (only text change log today) | Phase 2 |
| Changed dataset can't be exported (E-6) | Phase 2 |
| No Data View (list of cases) | Phase 1: `list` command with row limit |
| `check` not yet run inside claude.ai's sandbox | Before phase 1 (go/no-go, §6) |
| R reference suite not started; current tests compare readers and formats only | Phase 1, first task |
| CI: no 3.13, no no-pyreadstat run, no zip size check | Phase 1 |
| `.zsav` blocks decompressed without a size limit (§12) | Phase 1 |
| Default working folder is the current directory, so it can land inside a repo checkout | Phase 1: default to `/tmp/frimdata_work` or the sandbox home |

## 14. Open technical questions

1. If the claude.ai sandbox lacks scipy or statsmodels and can't install them, do we vendor distribution functions or stop at the go/no-go point?
2. SPSS-style tables, APA tables, or both by default? (PRD open question 3; it affects `tables.py`.)
3. Should SAV export get a built-in writer, or stay pyreadstat-only?
4. Keep `pingouin` as an optional cross-check in tests, or drop it?
