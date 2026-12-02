# PRD: Frimdata — an open-source, AI-assisted statistics web app

| | |
|---|---|
| **Status** | Draft v0.2 — tester version |
| **Date** | 2026-12-02 |
| **Product name** | Frimdata |
| **License** | Open source (proposed: Apache-2.0 or MIT) |

---

## 1. Summary

Frimdata is a free, open-source, browser-based statistical analysis tool for students and researchers. It covers the analyses most people use SPSS for (data editing, descriptive statistics, group comparisons, correlation and regression) with a point-and-click interface, and connects to Claude so users can describe their question in plain language, have Claude run the right analysis in Frimdata, and get the results explained in plain language and APA style.

The first release is a **tester version**: a small group of invited users, projects saved online to their account.

## 2. Problem

- **Cost and access.** Commercial statistics packages are expensive. Students lose access after graduation or depend on campus labs and limited licenses.
- **Installation friction.** Desktop software needs installation, licensing, and specific operating systems.
- **Choosing the right test is hard.** Students often don't know whether to use a t-test, Mann-Whitney, or ANOVA, or how to check assumptions.
- **Interpreting output is hard.** Traditional output is dense tables. Turning it into a correct write-up for a thesis or paper takes time and causes errors.
- **Existing free tools** either need programming (R, Python) or lack guidance on what to do and why.

## 3. Goals and non-goals

### Goals (v1)
1. Let a user sign in, import a dataset (CSV, XLSX, SAV) and run a standard analysis in under 5 minutes with no installation.
2. Cover the core analyses used in undergraduate and master's-level research.
3. Produce output that is correct (validated against reference implementations) and ready to report (APA-formatted tables and text).
4. Help users choose and interpret tests through Claude, using their own paid Claude plan, without hiding the underlying statistics.
5. Save projects online so testers can return to their work from any computer.
6. Be fully free and open source.

### Non-goals (v1)
- Advanced methods: factor analysis, reliability analysis (Cronbach's α), repeated-measures ANOVA, mixed models, SEM. (Planned for v2.)
- Real-time multi-user collaboration.
- Direct integrations with survey platforms (Qualtrics, Google Forms).
- A scripting/syntax language, and showing the equivalent Python/R code. (Decided: not now; may be revisited later.)
- An AI chat built into the Frimdata page itself (needs a separately billed Claude API key; see §6.5).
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

**AI (through Claude)**
- As a user, I add Frimdata as a connector in my Claude app once, and sign in to my Frimdata account.
- As a student, I can ask Claude about my Frimdata project in plain English ("Do men and women differ in exam anxiety?") and get a recommended test with reasons.
- As a student, Claude runs the analysis in Frimdata, and the result also appears in my project's output panel.
- As a student, I can ask Claude to explain any result in plain language.
- As a researcher, I can ask Claude for an APA-style results paragraph I can edit and copy.

**Output**
- As a user, all my results appear in an output panel in run order, and I can export them to Word (.docx), PDF, or HTML.
- As a user, my project (data + metadata + output) is saved online automatically, and I can reopen it from any computer after signing in.

## 6. Functional requirements

Priority: **P0** = required for launch, **P1** = should have for launch, **P2** = nice to have.

### 6.1 Data import and export
| ID | Requirement | Priority |
|---|---|---|
| D-1 | Import CSV (delimiter and encoding detection, header row option) | P0 |
| D-2 | Import Excel .xlsx (choose sheet, header row) | P0 |
| D-3 | Import SPSS .sav, preserving variable labels, value labels, measurement levels, and user-defined missing values | P0 |
| D-4 | Export data to CSV, XLSX, and SAV | P1 |
| D-5 | Projects (data, metadata, output history) saved online to the user's account, auto-saved, listed on a "My projects" page | P0 |
| D-6 | Sign in (email magic link or Google) and invite-only access for testers | P0 |
| D-7 | Delete a project and all its data permanently | P0 |
| D-8 | Download a project as a file (backup) | P1 |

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

### 6.5 AI through Claude (Frimdata connector)

The AI uses the owner's **paid Claude plan** (Pro/Max/Team). A Claude subscription cannot be used as an API key inside another app, so Frimdata provides a **remote MCP connector** that users add in Claude (claude.ai, desktop or mobile app). The conversation happens in Claude; Claude calls Frimdata's tools to read the project and run analyses. Frimdata pays nothing for AI usage.

| ID | Requirement | Priority |
|---|---|---|
| AI-1 | Remote MCP server with sign-in (OAuth) to the user's Frimdata account | P0 |
| AI-2 | Tools to list projects and read a project's variables (names, labels, types, measurement levels, value labels, N) | P0 |
| AI-3 | One tool per analysis in §6.3 (e.g. `independent_t_test(project, dv, group, options)`), returning the engine's results as structured data | P0 |
| AI-4 | Every analysis run by Claude is also saved to the project's output panel, marked "Run by Claude" | P0 |
| AI-5 | Tool to read existing outputs in a project, so Claude can explain or write up results already run in the web app | P0 |
| AI-6 | Tool descriptions that tell Claude to check assumptions, report effect sizes, and suggest alternatives when assumptions fail | P1 |
| AI-7 | Tools to compute/recode variables and filter cases | P2 |
| AI-8 | "Copy prompt for Claude" button on each output, as a fallback for users without the connector | P1 |

**Guardrails:**
- Claude never computes statistics itself. All numbers come from the Frimdata engine; Claude only chooses analyses and explains results.
- Tools return metadata and results, not raw rows. A tool that returns sample rows (e.g. for data checks) is opt-in per project.
- Read-only and analysis tools cannot change or delete data. Data-changing tools (AI-7) are clearly marked so Claude asks before using them.
- Frimdata works fully without Claude.

**Later option:** an AI chat panel inside the Frimdata page, using the Claude API (pay-per-use API key, billed separately from Claude plans). Not in the tester version.

## 7. Non-functional requirements

| Area | Requirement |
|---|---|
| **Correctness** | Every analysis has automated tests against reference results from R and/or statsmodels/SciPy, matching to at least 6 significant digits. A public validation report is published. |
| **Performance** | Import a 50k-row × 50-column file in < 5 s; standard analyses complete in < 2 s on that file; grid scrolls at 60 fps. |
| **Privacy & security** | Data stored encrypted at rest and sent over HTTPS only. Each user sees only their own projects. Users can delete a project permanently. Testers are told clearly that data is stored online and asked not to upload identifiable personal data during testing. No third-party tracking. |
| **Accessibility** | WCAG 2.1 AA: keyboard navigation for all dialogs and the grid, screen-reader labels, color-blind-safe chart palette. |
| **Browser support** | Latest two versions of Chrome, Edge, Firefox, Safari on desktop. Mobile is view-only in v1. |
| **Internationalization** | UI text externalized for translation; English at launch. Locale-aware decimal separators on import. |
| **Self-hosting** | One-command Docker Compose setup (web app, API, database) for anyone who wants to run their own copy. |
| **Backups** | Daily database and file-storage backups, kept 14 days. |

## 8. Proposed architecture

Online project saving and the Claude connector both need a server, so the statistics engine runs on the server in Python. The web app and Claude use the same engine, so results are always identical.

```
  Browser                                   Claude (user's paid plan)
  React + TypeScript web app                claude.ai / desktop / mobile
   • Data grid, dialogs, output viewer              │
   • Charts (Vega-Lite / Plotly)                    │ MCP over HTTPS (OAuth)
        │ HTTPS (REST)                              │
        ▼                                           ▼
  ┌──────────────────────── Frimdata server (Python) ─────────────────────┐
  │  FastAPI web API          MCP server (same app, /mcp endpoint)        │
  │        └──────────┬──────────────┘                                    │
  │                   ▼                                                   │
  │  Stats engine: pandas, SciPy, statsmodels, pingouin                   │
  │  File import: pyreadstat (.sav), openpyxl (.xlsx)                     │
  │  Auth: magic link / Google sign-in, OAuth for the Claude connector    │
  └───────────────────┬───────────────────────────────┬───────────────────┘
                      ▼                               ▼
            PostgreSQL (users, projects,      Object storage (datasets as
            variable metadata, outputs)       Parquet files, exports)
```

**Why this design:**
- One engine for the web app and Claude, validated once.
- Online saving is built in from the start.
- Mature Python statistics libraries, validated against R.

**Hosting for the tester version:** a single small cloud server or a managed platform (e.g. Render, Fly.io, Railway) plus managed Postgres and S3-compatible storage. Expected cost for <100 testers: low (roughly $20–50/month).

**Later option:** moving computation into the browser (Pyodide) for offline use and stronger privacy.

## 9. Key screens (UX outline)

1. **Sign-in** — invite-only during testing.
2. **My projects** — list of saved projects, New project (upload file), sample datasets.
3. **Main workspace** — Tabs: *Data View* | *Variable View*; top menu: *File, Edit, Data, Transform, Analyze, Graphs, Help*; save status indicator ("Saved").
4. **Analysis dialog** — Variable list on the left, target boxes (e.g., "Test variable", "Grouping variable") on the right, *Options* and *Plots* sub-sections, plus "Not sure? Ask Claude" (opens connector setup help).
5. **Output viewer** — Navigation tree + results; each result has *Copy*, *Copy prompt for Claude*, *Edit & re-run*. Results run by Claude are labeled.
6. **Connect to Claude** — Short guide with the connector URL and steps to add it in Claude.

Design principle: familiar to SPSS users (menus, data/variable views, dialogs) but with a modern look, an original visual design, and inline guidance for beginners.

## 10. Success metrics (tester version)

| Metric | Target |
|---|---|
| Active testers | 20–50 |
| Time from sign-in to first result (median) | < 3 minutes |
| Analysis discrepancies vs. reference implementations | 0 unresolved |
| Testers who connect Frimdata to Claude | ≥ 50% |
| Claude-run analyses where Claude picked an appropriate test (manual review of a sample) | ≥ 90% |
| Lost or corrupted projects | 0 |
| Tester satisfaction (survey, 1–5) | ≥ 4.0 |

## 11. Release plan

| Phase | Scope | Indicative duration |
|---|---|---|
| **0. Foundations** | Repo, CI, server + database + storage, sign-in, project save/list, import (CSV/XLSX/SAV), data grid, variable view | 6 weeks |
| **1. Core stats** | Descriptives, charts, t-tests, ANOVA, chi-square, non-parametric, correlation, output viewer | 8 weeks |
| **2. Regression + export** | Linear and logistic regression, DOCX/PDF export, transforms (compute/recode/filter) | 6 weeks |
| **3. Claude connector** | MCP server, OAuth, analysis tools, outputs saved to project, setup guide | 4 weeks |
| **4. Tester release** | Validation report, invite testers, feedback form, bug fixing | 4 weeks |
| **Later** | Public launch, in-app AI chat (Claude API), reliability/factor analysis/repeated-measures/mixed models, Python/R code view, in-browser computation, more languages | — |

## 12. Risks and mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| Incorrect statistical results | Very high (trust, research integrity) | Reference-test suite against R; public validation report; use established libraries |
| Claude gives wrong advice or misstates numbers | High | Claude never computes; tools return exact results; outputs saved in Frimdata as the source of truth; tool descriptions require effect sizes and assumption checks |
| Testers without a paid Claude plan can't use the AI | Medium | App is fully usable without Claude; "Copy prompt for Claude" works with any Claude plan |
| Data stored online (privacy, research ethics) | High | Encryption, per-user access, delete option, clear notice, no identifiable data during testing |
| Server and storage costs | Low | Small tester group; low-cost hosting |
| `.sav` edge cases (encodings, old versions) | Medium | pyreadstat; test corpus of real-world `.sav` files |
| Open-source sustainability | Medium | Clear contributor guide, modular analysis plugins, seek grants/sponsors |
| Trademark confusion with SPSS | Medium | Original name and visual design; don't use "SPSS" in product name or branding; describe compatibility factually ("opens .sav files") |

## 13. Decisions and open questions

**Decided**
- Name: **Frimdata**.
- AI: uses the owner's paid Claude plan through a Frimdata connector (MCP); no in-app AI chat for now.
- Projects are saved online (tester version).
- No Python/R code view for now; may be added later.

**Open**
1. Open-source license (MIT vs. Apache-2.0 vs. GPL)?
2. Sign-in method: email magic link, Google, or both?
3. How many testers, and who (which courses or research groups)?
4. Storage limits per tester (e.g. max file size 50 MB, max 20 projects)?
5. Which reporting style besides APA is needed (e.g., AMA, Harvard)?

## Appendix A: Glossary
- **APA style** — American Psychological Association reporting format for statistics.
- **Effect size** — size of an effect independent of sample size (e.g., Cohen's d, η², Cramér's V).
- **Measurement level** — nominal, ordinal, or scale; determines which analyses are valid.
- **MCP (Model Context Protocol)** — standard way to connect apps to Claude as "connectors"; Claude can call the app's tools.
- **.sav** — SPSS data file format.
