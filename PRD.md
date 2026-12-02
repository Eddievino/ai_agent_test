# PRD: Frimdata — SPSS-style statistics inside Claude

| | |
|---|---|
| **Status** | Draft v0.3 — personal tester version |
| **Date** | 2026-12-02 |
| **Product name** | Frimdata |
| **Form** | A Claude Skill, used only inside the owner's paid Claude plan |
| **License** | Open source (proposed: MIT) |

---

## 1. Summary

Frimdata is a **Claude Skill** that turns Claude into an SPSS-style statistics assistant. You upload a data file (CSV, Excel or SPSS `.sav`) in a Claude chat and ask a question in plain language. Claude uses Frimdata's scripts to run the right analysis, shows SPSS-style result tables and charts, explains the results, and writes them up in APA style.

There is **no website, no server and no hosting**. Everything runs inside Claude (claude.ai, desktop app) on the owner's paid plan, using Claude's built-in code execution. For now, the owner is the only user and the purpose is testing.

## 2. Problem

- Statistics software like SPSS is expensive and needs installing.
- Choosing the right test, checking assumptions, and writing up results correctly is hard.
- Claude can already run Python, but without guidance its analyses vary from chat to chat: different tests, missing effect sizes, inconsistent table layouts, no SPSS-style output.

Frimdata fixes the last point: it gives Claude a fixed, tested set of scripts and rules, so every analysis is done the same correct way, with consistent output.

## 3. Goals and non-goals

### Goals (tester version)
1. Upload a file in Claude and get a correct, well-formatted result within a couple of minutes.
2. Cover the core analyses used in student and research projects (§6.3).
3. Every number comes from Frimdata's tested scripts, never from Claude's own arithmetic.
4. Results that look familiar to SPSS users and are ready to report in APA style.
5. Zero running cost beyond the existing Claude subscription.

### Non-goals (for now)
- A website, desktop app, server, user accounts, or online project database.
- Other users. (Sharing the skill with others may come later.)
- Showing the equivalent Python/R code. (May be revisited later.)
- Advanced methods: factor analysis, reliability (Cronbach's α), repeated-measures ANOVA, mixed models.
- Very large datasets (target: up to ~100k rows × 100 columns).

## 4. User

**The owner** — uses Frimdata to test whether an SPSS-style workflow inside Claude works well, on their own datasets and sample datasets. Has a paid Claude plan with code execution and skills turned on.

## 5. How it works (user flow)

1. **One-time setup:** in Claude, turn on code execution and upload the Frimdata skill (a zip file) under *Settings → Capabilities → Skills*.
2. **Start:** open a chat (or a Claude Project), upload a data file, e.g. `survey.sav`.
3. **Overview:** Claude loads the file with Frimdata and shows a **Variable View**: each variable's name, label, type, measurement level, value labels, missing values, and N.
4. **Ask:** "Is there a difference in exam anxiety between men and women?"
5. **Recommend:** Claude names the test it will use (e.g. independent-samples t-test), the variables, and why, and runs it.
6. **Results:** SPSS-style tables (group statistics, Levene's test, t-test with Welch correction, Cohen's d, 95% CI), an assumption check, and a chart.
7. **Explain and write up:** a plain-language explanation and an APA-style paragraph.
8. **Export (optional):** a Word (.docx) report with all tables, charts and write-ups from the chat.
9. **Continue later:** keep the data file in a Claude Project so it is available in every chat in that project; download the Frimdata **codebook file** (variable settings, recodes) and re-upload it to pick up where you left off.

## 6. Functional requirements

Priority: **P0** = required for the tester version, **P1** = should have, **P2** = nice to have.

### 6.1 Data loading
| ID | Requirement | Priority |
|---|---|---|
| D-1 | Load CSV (detect delimiter, encoding, decimal comma) | P0 |
| D-2 | Load Excel .xlsx (choose sheet, header row) | P0 |
| D-3 | Load SPSS .sav with variable labels, value labels, measurement levels and user-defined missing values | P0 |
| D-4 | Guess measurement level (nominal / ordinal / scale) when the file has none, and show it for the user to correct | P0 |
| D-5 | Show a Variable View summary after loading | P0 |
| D-6 | Warn about problems: empty columns, numbers stored as text, odd codes like 99/-9 that may be missing values | P1 |

### 6.2 Data preparation (done by Claude through Frimdata scripts, on request)
| ID | Requirement | Priority |
|---|---|---|
| E-1 | Set/change variable labels, value labels, measurement level, missing values | P0 |
| E-2 | Compute new variables (e.g. mean of items, totals, log) | P0 |
| E-3 | Recode variables (e.g. reverse-score items, group ages into bands) | P0 |
| E-4 | Filter cases (e.g. only participants who finished) | P0 |
| E-5 | Every change is logged, and the log is saved in the codebook file | P1 |
| E-6 | Download the changed dataset as CSV, XLSX or SAV | P1 |

### 6.3 Analyses
Every analysis must report: correct statistics, effect sizes, 95% confidence intervals where they apply, and assumption checks where they apply.

**Descriptives and charts**
| ID | Requirement | Priority |
|---|---|---|
| A-1 | Frequencies (counts, %, valid %, cumulative %) | P0 |
| A-2 | Descriptives (N, mean, median, mode, SD, variance, range, min/max, SE, skewness, kurtosis) | P0 |
| A-3 | Crosstabs with row/column/total percentages | P0 |
| A-4 | Explore: by-group descriptives, Shapiro-Wilk, Q-Q plots | P1 |
| A-5 | Charts: histogram with normal curve, bar, box plot, scatter with fit line | P0 |

**Group comparisons**
| ID | Requirement | Priority |
|---|---|---|
| A-6 | One-sample t-test | P0 |
| A-7 | Independent-samples t-test with Levene's test and Welch correction; Cohen's d | P0 |
| A-8 | Paired-samples t-test; Cohen's d | P0 |
| A-9 | One-way ANOVA with post-hoc tests (Tukey HSD, Bonferroni, Games-Howell); η² | P0 |
| A-10 | Chi-square test of independence and goodness of fit; Cramér's V; Fisher's exact test for 2×2 | P0 |
| A-11 | Mann-Whitney U, Wilcoxon signed-rank, Kruskal-Wallis, Friedman | P0 |

**Correlation and regression**
| ID | Requirement | Priority |
|---|---|---|
| A-12 | Pearson and Spearman correlation matrix with p-values and CIs | P0 |
| A-13 | Multiple linear regression: B, SE, β, t, p, CIs, R², adj. R², F, VIF, Durbin-Watson, residual plots | P0 |
| A-14 | Binary logistic regression: B, odds ratios with CIs, Nagelkerke R², classification table, Hosmer-Lemeshow | P0 |
| A-15 | Categorical predictors with automatic dummy coding | P1 |

### 6.4 Output
| ID | Requirement | Priority |
|---|---|---|
| O-1 | Results shown in the chat as SPSS-style tables with clear titles and footnotes (e.g. "a. Levene's test significant, equal variances not assumed") | P0 |
| O-2 | Charts shown as images in the chat, in a consistent Frimdata style | P0 |
| O-3 | APA-style results paragraph for every analysis, on request or by default | P0 |
| O-4 | Plain-language explanation, at beginner or advanced level | P0 |
| O-5 | Word (.docx) report with APA-formatted tables, charts and write-ups | P1 |
| O-6 | Each result states the analysis settings used, so it can be repeated exactly | P1 |

### 6.5 Claude's behavior (rules in the skill)
| ID | Rule | Priority |
|---|---|---|
| R-1 | Always compute with Frimdata scripts; never calculate or round statistics by hand | P0 |
| R-2 | Before running, state the test, the variables and the reason in one or two lines | P0 |
| R-3 | Pick tests using Frimdata's test-selection guide (by question type, number of groups, measurement level, paired/independent) | P0 |
| R-4 | Check assumptions; if one fails, say so and run or suggest the alternative (e.g. Welch, Mann-Whitney) | P0 |
| R-5 | Ask a short question when the request is ambiguous (e.g. which variable is the outcome) instead of guessing | P0 |
| R-6 | Copy every number in explanations and write-ups from the script output exactly | P0 |
| R-7 | Never change the original uploaded file; work on a copy | P0 |
| R-8 | Warn when the sample is too small for the test, or groups are very unequal | P1 |

## 7. Skill design

```
frimdata/
├── SKILL.md                 # When to use Frimdata, workflow, rules (§6.5), how to call scripts
├── scripts/
│   ├── frimdata/            # Python package used by all scripts
│   │   ├── io.py            # load CSV/XLSX/SAV, codebook save/load, export
│   │   ├── metadata.py      # variable view, measurement levels, missing values
│   │   ├── transform.py     # compute, recode, filter, change log
│   │   ├── descriptives.py  # frequencies, descriptives, crosstabs, explore
│   │   ├── compare.py       # t-tests, ANOVA, chi-square, non-parametric
│   │   ├── relate.py        # correlation, linear and logistic regression
│   │   ├── charts.py        # matplotlib charts in Frimdata style
│   │   ├── tables.py        # SPSS-style and APA-style table rendering
│   │   └── report.py        # Word report (python-docx)
│   └── run.py               # one command-line entry point: run.py <analysis> --data ... --options ...
├── reference/
│   ├── test_selection.md    # decision guide for choosing a test
│   ├── assumptions.md       # each test's assumptions and alternatives
│   ├── apa_style.md         # APA reporting templates per test
│   └── interpretation.md    # effect-size benchmarks, how to explain results
└── tests/                   # reference results (from R) and the test suite — kept in the repo, not in the uploaded zip
```

**How Claude uses it:** Claude reads `SKILL.md`, loads the uploaded file with `run.py load`, then calls `run.py <analysis>` with the chosen variables. Scripts return a structured result (JSON) plus formatted tables and chart files. Claude shows the tables and charts and writes the explanation from the JSON.

**Libraries:** pandas, NumPy, SciPy, statsmodels, matplotlib, openpyxl, python-docx. For `.sav` files: pyreadstat if available in Claude's sandbox; otherwise a fallback (see §10).

**Keeping work between chats:** Claude Skills cannot save data on their own. Persistence comes from:
- a **Claude Project** holding the data files, and
- the **codebook file** (`<name>.frimdata.json`: variable settings, recodes, filters, change log) that Frimdata creates and the owner downloads and re-uploads.

## 8. Non-functional requirements

| Area | Requirement |
|---|---|
| **Correctness** | Every analysis tested against reference results from R, matching to 6 significant digits. Tests run automatically in this repo (GitHub Actions). |
| **Speed** | Load a 50k-row file and run a standard analysis in under 30 seconds inside Claude. |
| **Consistency** | Same data and request give the same test, the same numbers and the same table layout every time. |
| **Size** | Skill zip small enough to upload to Claude (target < 1 MB; no bundled datasets except a few small samples). |
| **Privacy** | Data stays inside the owner's Claude account. Frimdata sends nothing anywhere else. |
| **Cost** | No cost beyond the Claude subscription. Large analyses count toward the plan's usage limits. |

## 9. Success criteria (testing)

| Criterion | Target |
|---|---|
| Test datasets analyzed | ≥ 10 real or sample datasets, including at least 3 `.sav` files |
| Correct test chosen by Claude (owner's review) | ≥ 9 out of 10 requests |
| Numbers matching reference results | 100% |
| Numbers in Claude's write-ups matching the script output | 100% |
| Time from upload to first result | < 2 minutes |
| Owner would use it instead of SPSS for a real project | Yes / No at end of testing |

## 10. Risks and mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| A needed library (e.g. pyreadstat for `.sav`) is missing in Claude's sandbox and can't be installed | High for `.sav` support | Check in phase 0. Fallbacks: bundle a pure-Python `.sav` reader, or convert `.sav` to CSV + codebook outside Claude |
| Claude skips the scripts and calculates on its own | High | Strong rules in `SKILL.md`; owner checks against the test datasets; scripts print a "Frimdata" marker on every result |
| Claude miscopies numbers into the write-up | Medium | Scripts also produce the APA sentence with numbers filled in; Claude adapts the wording but keeps the numbers |
| Work is lost between chats | Medium | Claude Projects for files; codebook file for settings and changes |
| Plan usage limits hit with large files or many analyses | Low | Keep script output short; summarize large tables |
| Trademark confusion with SPSS | Low (private use) | Don't use "SPSS" in the name; describe as "opens .sav files" |

## 11. Release plan

| Phase | Scope | Indicative duration |
|---|---|---|
| **0. Sandbox check** | Confirm which libraries Claude's code execution has (pandas, SciPy, statsmodels, pyreadstat, python-docx); minimal skill that loads CSV/XLSX/SAV and shows the Variable View | 1 week |
| **1. Core analyses** | Descriptives, charts, t-tests, ANOVA, chi-square, non-parametric tests; SPSS-style tables; test suite against R | 3 weeks |
| **2. Relationships + prep** | Correlation, linear and logistic regression, compute/recode/filter, codebook file | 3 weeks |
| **3. Guidance + reporting** | Test-selection guide, assumption handling, APA write-ups, Word report | 2 weeks |
| **4. Testing** | Owner tests on ≥ 10 datasets, fix issues, tune `SKILL.md` | 2 weeks |
| **Later** | Share with others; online connector or website if needed; Python/R code view; advanced analyses | — |

## 12. Decisions and open questions

**Decided**
- Name: **Frimdata**.
- Runs only inside the owner's paid Claude plan, as a **Claude Skill**. No website, no server, no hosting.
- For now the owner is the only user; the goal is testing.
- No Python/R code view for now; may be added later.
- Data import: CSV, XLSX, SAV.

**Open**
1. Open-source license (MIT proposed)?
2. Which Claude surface will be used most: claude.ai in the browser or the desktop app? (Both support skills; worth testing both.)
3. Should results show SPSS-style tables, APA tables, or both by default?
4. Which sample datasets to include for testing?

## Appendix A: Glossary
- **Claude Skill** — a folder of instructions and scripts uploaded to Claude; Claude loads it when a task matches and can run its scripts with code execution.
- **Code execution** — Claude's built-in ability to run Python in a secure sandbox inside the chat.
- **Claude Project** — a workspace in Claude where uploaded files are available to every chat in it.
- **Codebook file** — Frimdata's file with variable settings and the log of data changes.
- **APA style** — American Psychological Association reporting format for statistics.
- **Effect size** — size of an effect independent of sample size (e.g., Cohen's d, η², Cramér's V).
- **.sav** — SPSS data file format.
