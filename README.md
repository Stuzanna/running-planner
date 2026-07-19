# Running Planner — Half Marathon (4 Oct 2026)

A simple **2-runs-a-week** half-marathon plan: one **long run** (progressing distance) and one
**varied run** (easy / tempo / intervals) each week, building from post-marathon recovery to a
half-marathon PB attempt (~2:10).

## Files
- **`build_plan.py`** — generates the plan. Paces are derived from the athlete's own PRs
  (5K 27:34, 10K 59:12, Half 2:13:14); long-run progression peaks at 20 km then tapers.
- **`plan.csv`** — the generated schedule (source of truth), one row per run.
- **`index.html`** — a dependency-free page that renders `plan.csv` (countdown, week-by-week
  cards, paces, weekly volume).

## Usage
Regenerate the plan (e.g. after changing run days or distances in `build_plan.py`):
```bash
python3 build_plan.py
```

View the plan — browsers can't read local files directly, so serve the folder:
```bash
python3 -m http.server 8000
# then open http://localhost:8000/
```

## Customising
In `build_plan.py`: `LONG_RUN_DAY` / `VARIED_DAY` (Mon=0…Sun=6) set the run days,
`LONG_KM` sets the long-run progression, and `GOAL_HALF_SECONDS` sets the target race time.

## How the training data was analysed
The plan's distances and paces were derived from a personal Strava export (a raw activities
`.csv` plus per-second `.fit.gz` GPS/HR streams). That export is **not included in this repo** —
it's personal account data and stays local.

The method: rather than loading the export wholesale, small Python passes parsed the activities
CSV and printed only compact aggregates (weekly volume, longest runs, median paces). The
per-second `.fit.gz` files weren't needed — the CSV already carries per-activity distance, time
and pace. One gotcha worth recording: the Strava CSV has duplicate column headers and quoted
fields with embedded commas, so it must be parsed with a real CSV reader, not `awk`/`cut`.

The resulting pace anchors are baked into `build_plan.py` (see `PRS` and `GOAL_HALF_SECONDS`), so
the plan regenerates without needing the original export.
