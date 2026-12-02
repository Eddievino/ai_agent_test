# PRD: OpenStat — an open-source, AI-assisted statistics web app

| | |
|---|---|
| **Status** | Draft v0.1 |
| **Date** | 2026-12-02 |
| **Working name** | OpenStat (placeholder) |
| **License** | Open source (proposed: Apache-2.0 or MIT) |

---

## 1. Summary

OpenStat is a free, open-source, browser-based statistical analysis tool for students and researchers. It covers the analyses most people use SPSS for (data editing, descriptive statistics, group comparisons, correlation and regression) with a point-and-click interface, and adds an AI assistant that recommends the right test, runs it, and explains the results in plain language and APA style.

## 2. Problem

- **Cost and access.** Commercial statistics packages are expensive. Students lose access after graduation or depend on campus labs and limited licenses.
- **Installation friction.** Desktop software needs installation, licensing, and specific operating systems.
- **Choosing the right test is hard.** Students often don't know whether to use a t-test, Mann-Whitney, or ANOVA, or how to check assumptions.
- **Interpreting output is hard.** Traditional output is dense tables. Turning it into a correct write-up for a thesis or paper takes time and causes errors.
- **Existing free tools** either need programming (R, Python) or lack guidance on what to do and why.

## 3. Goals and non-goals

### Goals (v1)
1. Let a user import a dataset (CSV, XLSX, SAV) and run a standard analysis in under 5 minutes with no installation.
2. Cover the core analyses used in undergraduate and master's-level research.
3. Produce output that is correct (validated against reference implementations) and ready to report (APA-formatted tables and text).
4. Help users choose and interpret tests through an AI assistant, without hiding the underlying statistics.
5. Be fully free and open source, and easy to self-host.

### Non-goals (v1)
- Advanced methods: factor analysis, reliability analysis (Cronbach's α), repeated-measures ANOVA, mixed models, SEM. (Planned for v2.)
- Real-time multi-user collaboration.
- Direct integrations with survey platforms (Qualtrics, Google Forms).
- A scripting/syntax language. (A "view as Python/R code" export is considered for v2.)
- Big-data scale (target: datasets up to ~1M cells in v1).

## 4. Target users

| Persona | Description | Key needs |
|---|---|---|
| **Priya, undergraduate student** | Psychology student in a stats course, doing her first research project. Little stats confidence. | Guidance on which test to use, plain-language explanations, APA output to paste into reports. |
| **Daniel, master's/PhD researcher** | Social-science researcher analyzing survey data for a thesis. Has used SPSS at university. | Familiar workflow, `.sav` import with labels, trustworthy results, assumption checks, exportable tables. |
| **Dr. Lee, instructor (secondary)** | Teaches intro statistics. | A free tool students can use on any computer; consistent, correct output. |

## 5. User stories

**Data**
- As a student, I can upload a CSV, Excel, or SPSS file and see it in a spreadsheet-style grid.
- As a researcher, I keep my SPSS variable labels, value labels, and missing-value definitions when importing a `.sav` file.
- As a user, I can define each variable's type (numeric, string, date), measurement level (nominal, ordinal, scale), labels, and missing values.
- As a user, I can recode variables, compute new variables, and filter/select cases.

**Analysis**
- As a user, I can run an analysis from menus by picking variables in a dialog.
- As a user, I see assumption checks (e.g., normality, equal variances) next to the results, with a warning when an assumption is violated and a suggested alternative.
- As a user, I can see effect sizes and confidence intervals, not only p-values.

**AI assistant**
- As a student, I can describe my research question in plain English ("Do men and women differ in exam anxiety?") and get a recommended test with reasons.
- As a student, I can click "Explain" on any output to get a plain-language interpretation.
- As a researcher, I can get an APA-style results paragraph I can edit and copy.

**Output**
- As a user, all my results appear in an output panel in run order, and I can export them to Word (.docx), PDF, or HTML.
- As a user, I can save my project (data + metadata + output) and reopen it later.

## 6. Functional requirements

Priority: **P0** = required for launch, **P1** = should have for launch, **P2** = nice to have.

### 6.1 Data import and export
| ID | Requirement | Priority |
|---|---|---|
| D-1 | Import CSV (delimiter and encoding detection, header row option) | P0 |
| D-2 | Import Excel .xlsx (choose sheet, header row) | P0 |
| D-3 | Import SPSS .sav, preserving variable labels, value labels, measurement levels, and user-defined missing values | P0 |
| D-4 | Export data to CSV, XLSX, and SAV | P1 |
| D-5 | Save/open a project file (data, metadata, output history) | P0 |

### 6.2 Data editor
| ID | Requirement | Priority |
|---|---|---|
| E-1 | **Data View**: virtualized spreadsheet grid, editable cells, smooth with 100k rows | P0 |
| E-2 | **Variable View**: name, type, label, value labels, missing values, measurement level | P0 |
| E-3 | Toggle display of values vs. value labels | P0 |
| E-4 | Compute variable (formula builder: arithmetic, mean/sum of variables, log, etc.) | P0 |
| E-5 | Recode into same/different variable | P0 |
| E-6 | Select/filter cases by condition | P0 |
| E-7 | Sort cases; undo/redo | P1 |
| E-8 | Split file (run analyses per group) | P2 |

### 6.3 Analyses (v1 scope)
Every analysis must include: correct statistics, effect sizes, 95% confidence intervals where applicable, and assumption checks where applicable.

**Descriptives and charts**
| ID | Requirement | Priority |
|---|---|---|
| A-1 | Frequencies (counts, percentages, cumulative %) | P0 |
| A-2 | Descriptives (n, mean, median, mode, SD, variance, range, min/max, SE, skewness, kurtosis) | P0 |
| A-3 | Crosstabs with row/column/total percentages | P0 |
| A-4 | Explore: by-group descriptives, normality tests (Shapiro-Wilk, K-S), Q-Q plots | P1 |
| A-5 | Charts: histogram (with normal curve), bar, box plot, scatter plot (with fit line), pie | P0 |

**Group comparisons**
| ID | Requirement | Priority |
|---|---|---|
| A-6 | One-sample t-test | P0 |
| A-7 | Independent-samples t-test with Levene's test and Welch correction; Cohen's d | P0 |
| A-8 | Paired-samples t-test; Cohen's d | P0 |
| A-9 | One-way ANOVA with post-hoc tests (Tukey HSD, Bonferroni, Games-Howell); η² | P0 |
| A-10 | Chi-square test of independence and goodness of fit; Cramér's V; Fisher's exact test for 2×2 | P0 |
| A-11 | Non-parametric: Mann-Whitney U, Wilcoxon signed-rank, Kruskal-Wallis, Friedman | P0 |

**Correlation and regression**
| ID | Requirement | Priority |
|---|---|---|
| A-12 | Pearson and Spearman correlation (matrix, p-values, CIs) | P0 |
| A-13 | Multiple linear regression: coefficients, standardized β, R², adj. R², F-test, residual plots, VIF, Durbin-Watson | P0 |
| A-14 | Binary logistic regression: odds ratios with CIs, classification table, Nagelkerke R², Hosmer-Lemeshow | P0 |
| A-15 | Categorical predictors via automatic dummy coding | P1 |

### 6.4 Output viewer
| ID | Requirement | Priority |
|---|---|---|
| O-1 | Output panel listing results in run order with a navigation tree | P0 |
| O-2 | Tables rendered in APA style (toggle: APA / detailed) | P0 |
| O-3 | Export output to DOCX, PDF, HTML; copy single table/chart | P0 |
| O-4 | Show the settings used for each analysis, with "re-run with changes" | P1 |

### 6.5 AI assistant
| ID | Requirement | Priority |
|---|---|---|
| AI-1 | **Test advisor**: user describes a question in plain language; assistant identifies variables from the dataset, recommends a test, explains why, and opens the pre-filled dialog | P0 |
| AI-2 | **Explain results**: plain-language interpretation of any output, at selectable depth (beginner / advanced) | P0 |
| AI-3 | **APA write-up**: generate an editable APA-style results paragraph from an output | P0 |
| AI-4 | **Assumption guidance**: when an assumption fails, explain what it means and suggest alternatives | P1 |
| AI-5 | **Chat about data**: free-form Q&A grounded in the current dataset and output | P1 |

**AI guardrails (must hold for all AI features):**
- The AI never computes statistics itself. All numbers come from the statistics engine; the AI only selects analyses and explains engine output.
- Every number in AI-generated text must match the engine output (automated check before display).
- The user always confirms before an analysis runs; the AI shows which test and variables it chose.
- Raw data is not sent to the model by default. Only variable metadata (names, labels, types) and computed results are sent. Sending sample rows needs explicit opt-in.
- AI is optional: the app is fully usable with AI turned off.
- Clear label on AI-generated content: "AI-generated — check before use."

## 7. Non-functional requirements

| Area | Requirement |
|---|---|
| **Correctness** | Every analysis has automated tests against reference results from R and/or statsmodels/SciPy, matching to at least 6 significant digits. A public validation report is published. |
| **Performance** | Import a 50k-row × 50-column file in < 5 s; standard analyses complete in < 2 s on that file; grid scrolls at 60 fps. |
| **Privacy** | By default, data stays on the user's device (in-browser computation, see §8). No account required. No telemetry without opt-in. |
| **Accessibility** | WCAG 2.1 AA: keyboard navigation for all dialogs and the grid, screen-reader labels, color-blind-safe chart palette. |
| **Browser support** | Latest two versions of Chrome, Edge, Firefox, Safari on desktop. Mobile is view-only in v1. |
| **Offline** | Works offline after first load (PWA), except AI features. |
| **Internationalization** | UI text externalized for translation; English at launch. Locale-aware decimal separators on import. |
| **Self-hosting** | Deployable as a static site; one-command Docker image for the optional AI proxy. |

## 8. Proposed architecture

```
┌──────────────────────── Browser ────────────────────────┐
│  React + TypeScript UI                                  │
│   • Data grid (virtualized)  • Dialogs  • Output viewer │
│   • Charts (Vega-Lite / Plotly)                         │
│                    │                                    │
│                    ▼                                    │
│  Stats engine in a Web Worker: Pyodide (Python in WASM) │
│   • pandas, SciPy, statsmodels, pingouin                │
│   • pyreadstat (.sav), openpyxl (.xlsx)                 │
└────────────────────┬────────────────────────────────────┘
                     │ metadata + results only (AI features)
                     ▼
        Optional AI proxy (small server, self-hostable)
        • Calls an LLM API (bring-your-own-key or hosted)
        • Tool-calling: run_analysis(test, variables, options)
```

**Why in-browser computation (Pyodide):** data never leaves the device (important for research ethics and human-subjects data), no server cost for a free project, and it reuses mature, validated Python statistics libraries.

**Risk:** Pyodide has a large first download (~10–20 MB) and slower startup. Mitigation: lazy-load packages, cache with a service worker, show progress. Fallback option: a Python (FastAPI) backend with the same engine API, for self-hosters who prefer it.

**AI integration:** the LLM gets a set of tools that mirror the analysis menu (e.g., `independent_t_test(dv, group, options)`). The model proposes a tool call → the UI shows it for confirmation → the engine runs it → results are passed back for interpretation. Cost options for a free product: bring-your-own API key, institution-hosted proxy, or a rate-limited free hosted tier funded by sponsors/grants.

## 9. Key screens (UX outline)

1. **Start screen** — Open file / sample datasets / recent projects.
2. **Main workspace** — Tabs: *Data View* | *Variable View*; top menu: *File, Edit, Data, Transform, Analyze, Graphs, Help*; collapsible AI assistant panel on the right.
3. **Analysis dialog** — Variable list on the left, target boxes (e.g., "Test variable", "Grouping variable") on the right, *Options* and *Plots* sub-sections, plus "Not sure? Ask the assistant."
4. **Output viewer** — Navigation tree + results; each result has *Explain*, *APA write-up*, *Copy*, *Edit & re-run*.

Design principle: familiar to SPSS users (menus, data/variable views, dialogs) but with a modern look, an original visual design, and inline guidance for beginners.

## 10. Success metrics

| Metric | Target (12 months after launch) |
|---|---|
| Monthly active users | 10,000 |
| Time from file upload to first result (median) | < 3 minutes |
| Analysis error rate vs. reference implementations | 0 known unresolved discrepancies |
| AI test-advisor acceptance (user runs the recommended test) | ≥ 70% |
| AI numerical-accuracy check failures shown to users | 0 |
| Course adoptions (instructors using it in teaching) | 25 courses |
| GitHub stars / external contributors | 2,000 / 30 |
| User satisfaction (in-app survey, 1–5) | ≥ 4.2 |

## 11. Release plan

| Phase | Scope | Indicative duration |
|---|---|---|
| **0. Foundations** | Repo, CI, Pyodide engine spike, data model, import (CSV/XLSX/SAV), data grid, variable view | 6 weeks |
| **1. Core stats (alpha)** | Descriptives, charts, t-tests, ANOVA, chi-square, non-parametric, correlation, output viewer | 8 weeks |
| **2. Regression + export (beta)** | Linear and logistic regression, DOCX/PDF export, project save, transforms (compute/recode/filter) | 6 weeks |
| **3. AI assistant** | Test advisor, explain, APA write-up, guardrails, AI proxy | 6 weeks |
| **4. Public v1.0** | Validation report, accessibility audit, docs and tutorials, sample datasets | 4 weeks |
| **v2 (later)** | Reliability, factor analysis, repeated-measures ANOVA, mixed models, syntax/code export, more languages | — |

## 12. Risks and mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| Incorrect statistical results | Very high (trust, research integrity) | Reference-test suite against R; public validation report; use established libraries |
| AI gives wrong advice or invents numbers | High | AI never computes; numeric cross-check; user confirmation; clear labeling |
| LLM costs for a free product | Medium | Bring-your-own-key, institutional hosting, rate limits, AI optional |
| Pyodide performance / load time | Medium | Lazy loading, caching, Web Worker, server-backend fallback |
| `.sav` edge cases (encodings, old versions) | Medium | pyreadstat; test corpus of real-world `.sav` files |
| Open-source sustainability | Medium | Clear contributor guide, modular analysis plugins, seek grants/sponsors |
| Trademark confusion with SPSS | Medium | Original name and visual design; don't use "SPSS" in product name or branding; describe compatibility factually ("opens .sav files") |

## 13. Open questions

1. Final product name and license (MIT vs. Apache-2.0 vs. GPL)?
2. AI model access: bring-your-own-key only, or also a free hosted tier? Who funds it?
3. Should v1 include a "show equivalent Python/R code" view for teaching? (Currently v2.)
4. Is a logged-in cloud save needed in v1, or is local project-file save enough?
5. Which universities/instructors can we recruit as pilot users for beta?
6. Which reporting style besides APA is needed (e.g., AMA, Harvard)?

## Appendix A: Glossary
- **APA style** — American Psychological Association reporting format for statistics.
- **Effect size** — size of an effect independent of sample size (e.g., Cohen's d, η², Cramér's V).
- **Measurement level** — nominal, ordinal, or scale; determines which analyses are valid.
- **Pyodide** — Python runtime compiled to WebAssembly, runs in the browser.
- **.sav** — SPSS data file format.
