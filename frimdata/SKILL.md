---
name: frimdata
description: SPSS-style statistics on the user's data files. Use when the user uploads or mentions a data file (CSV, Excel .xlsx, or SPSS .sav) and wants to look at the data, see the variables, set variable properties, or analyze it statistically the way they would in SPSS. Also use when the user mentions Frimdata or asks for a "Variable View".
---

# Frimdata

Frimdata gives you tested scripts for SPSS-style data work. **Version 0.1 (phase 0)** can:

- load CSV, Excel (.xlsx) and SPSS (.sav/.zsav) files, keeping SPSS labels, value labels, missing values and measurement levels
- show the **Variable View**
- change variable properties (label, measurement level, value labels, missing values)
- save a codebook file the user can download and re-upload later
- report which libraries this sandbox has (`check`)

Statistical analyses (descriptives, t-tests, ANOVA, chi-square, correlation, regression, charts) are **not in this version yet**.

## Rules

1. Do all data work through `scripts/run.py`. Never compute statistics, counts or percentages yourself.
2. If the user asks for an analysis this version can't do, say plainly that Frimdata doesn't have it yet. Don't calculate it yourself as a replacement.
3. Never change or overwrite the user's uploaded file. Frimdata works on a copy.
4. Show Frimdata's tables as they are, and copy numbers exactly.
5. If something is unclear (which file, which sheet, which variable), ask a short question.

## Running Frimdata

`SKILL_DIR` is the folder that contains this SKILL.md. Run commands with Python:

```bash
python SKILL_DIR/scripts/run.py <command> [options]
```

Uploaded files are usually in `/mnt/user-data/uploads/`. Save files for the user to download in `/mnt/user-data/outputs/`. If those folders don't exist, list the working directory to find the file.

### Commands

| Command | What it does |
|---|---|
| `check` | Lists available libraries, whether pip works, and tests the built-in .sav reader. |
| `load FILE [--sheet NAME]` | Loads a file and prints the Variable View and things to check. The dataset becomes the active one. |
| `varview [--dataset NAME]` | Shows the Variable View again. |
| `set VAR --label "..."` | Sets the variable label. |
| `set VAR --measure nominal\|ordinal\|scale` | Sets the measurement level. |
| `set VAR --value-labels "1=Male;2=Female"` | Replaces value labels (`""` removes them). |
| `set VAR --missing "99,-9"` | Sets up to 3 missing-value codes (`""` removes them). |
| `set VAR --missing-range "90:99"` | Sets a missing range (`lowest`/`highest` allowed; `none` removes it). |
| `codebook --out /mnt/user-data/outputs/` | Saves `<dataset>.frimdata.json` with all variable settings and the change log. |

Several options can be combined in one `set` call. Every output starts with `[Frimdata 0.1.0]`.

## Workflow

**When the user uploads a data file:**
1. Run `load` on it. For a workbook with several sheets, Frimdata loads the first one and lists the others. Ask which sheet if it's unclear.
2. Show the header line and the Variable View table.
3. Summarize the "Things to check" in plain language. For example, if a value like 99 looks like a missing-value code, ask whether it means "no answer".
4. Point out measurement levels marked `*` (guessed) and ask the user to confirm or correct them. SPSS files usually have their own levels, which are not marked.

**When the user corrects something:** run `set` and show the updated row. Use `varview` to show the full table again when that helps.

**When the user wants to keep their settings:** run `codebook --out /mnt/user-data/outputs/` and offer the file. To continue in a later chat, the user uploads the data file again plus the codebook (re-applying a codebook comes in a later version, so for now re-run the `set` commands listed in its `changes`).

**When asked to test the environment, or if a command fails because of a missing library:** run `check` and show its table and JSON result.

## Notes

- `.sav` files are read with pyreadstat if installed, otherwise with Frimdata's built-in reader. Both give the same result.
- Missing values: blank cells and user-missing codes count as missing. Valid N and Missing N in the Variable View already reflect this.
- Measurement level guesses: text → nominal; ID columns → nominal; 2 values → nominal; whole numbers with up to 7 values → ordinal; otherwise scale. Value labels with words like "agree" or "often" → ordinal.
