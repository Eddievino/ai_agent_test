# Frimdata

SPSS-style statistics inside Claude, built as a **Claude Skill**. See [PRD.md](PRD.md) for requirements and [TRD.md](TRD.md) for the technical design.

**Status:** phase 0. The skill loads CSV, Excel and SPSS `.sav` files and shows the Variable View. It doesn't do any analyses yet.

## Install in Claude

1. Build the zip (or download `frimdata.zip` from a release):
   ```bash
   python tools/build_skill.py
   ```
2. In Claude, open **Settings → Capabilities**, turn on **Code execution and file creation**, then under **Skills** upload `dist/frimdata.zip`.
3. In a new chat, upload a data file (try `samples/exam_anxiety.sav`) and say: *"Load this with Frimdata and show the Variable View."*

## Phase 0 sandbox check

In a Claude chat with the skill turned on, say:

> Run the Frimdata environment check and show me the full result.

Paste the JSON result back into the development session. It shows which libraries Claude's sandbox has, so the next phases can be planned around them.

## Repository layout

| Path | Contents |
|---|---|
| `frimdata/` | The skill: `SKILL.md`, `scripts/run.py`, the `frimdata` Python package, and a self-test file |
| `samples/` | Made-up example data (exam anxiety survey) as `.sav`, `.csv`, a European-style `.csv` and `.xlsx` |
| `tests/` | Test suite (`python -m pytest`) |
| `tools/` | `make_samples.py` (creates the sample files), `build_skill.py` (builds the zip) |

## Development

```bash
pip install -r requirements-dev.txt
python -m pytest -q
```
