#!/usr/bin/env python3
"""
Half-marathon training-plan generator.

Simple 2-runs-a-week plan for a half marathon on Sun 4 Oct 2026:
  - a LONG run (progressing distance) on the long-run day, and
  - a VARIED second run (easy / tempo / intervals) on the other day.

Design basis (from the athlete's Strava data + best-effort PRs):
  - Deep endurance base: marathon 4:59:21 (Apr 2026), but low volume since
    (~10-25 km/week May-Jul), so the plan REBUILDS gently before peaking.
  - Training paces are derived from the athlete's own PRs below, not guessed.

Run:   python3 build_plan.py            # writes plan.csv
Days:  edit LONG_RUN_DAY / VARIED_DAY, or pass --long-day / --varied-day.
"""
import argparse
import csv
from datetime import date, timedelta

RACE_DATE = date(2026, 10, 4)      # Sunday
RACE_DISTANCE_KM = 21.1
WEEKS = 12                          # full training weeks up to and incl. race week

# Day of week: Mon=0 .. Sun=6
LONG_RUN_DAY = 6                    # Sunday (matches race day)
VARIED_DAY = 2                      # Wednesday

# --- Athlete PRs (from Strava best efforts) -> seconds -------------------
PRS = {
    "5k":   27 * 60 + 34,          # 27:34
    "10k":  59 * 60 + 12,          # 59:12
    "half": 2 * 3600 + 13 * 60 + 14,  # 2:13:14
}
GOAL_HALF_SECONDS = 2 * 3600 + 10 * 60  # target 2:10:00 (a PB over 2:13:14)


def mmss(sec_per_km: float) -> str:
    """Seconds/km -> 'm:ss/km'."""
    sec_per_km = round(sec_per_km)
    return f"{sec_per_km // 60}:{sec_per_km % 60:02d}/km"


def derive_paces() -> dict:
    """Training paces (sec/km) anchored to the athlete's PRs."""
    p5k = PRS["5k"] / 5.0
    p10k = PRS["10k"] / 10.0
    phalf = PRS["half"] / RACE_DISTANCE_KM
    goal = GOAL_HALF_SECONDS / RACE_DISTANCE_KM
    return {
        "easy":     phalf + 35,        # comfortable, conversational
        "long":     phalf + 20,        # steady long-run effort
        "tempo":    p10k + 8,          # threshold, ~10k+ effort
        "interval": p5k - 5,           # VO2, ~5k effort for 800m-1km reps
        "goal":     goal,              # target half-marathon race pace
    }


# --- Long-run progression (km), Sundays --------------------------------
#  Athlete is returning from ~3 weeks off (prior peak ~13 km/week), so week 1
#  is a genuine easy re-entry, not a build from 13 km.  Build ~1-2 km/week with
#  a cutback every ~3rd week, peak 17 km two weeks out, then taper.
#  * = cutback/recovery week.  Wk 12 = race.
LONG_KM = [7, 9, 7, 10, 12, 10, 13, 15, 12, 17, 12, RACE_DISTANCE_KM]
CUTBACK = {3, 6, 9}

# --- Varied second run: (label, distance_km, workout, pace_key) ---------
def varied_plan(paces):
    T = mmss(paces["tempo"])
    I = mmss(paces["interval"])
    E = mmss(paces["easy"])
    G = mmss(paces["goal"])
    #  First 3 weeks: easy only, just rebuild the running habit and volume
    #  after time off.  Quality (tempo/intervals) is introduced from week 4.
    return [
        ("Easy",      4,  f"Easy conversational run, walk breaks if needed",   E),
        ("Easy",      5,  f"Easy conversational run",                          E),
        ("Easy",      4,  f"Easy run + 4 x 20 s strides (cutback week)",       E),
        ("Tempo",     5,  f"2 km easy + 2 km @ {T} tempo + 1 km easy",         T),
        ("Tempo",     6,  f"2 km easy + 3 km @ {T} tempo + 1 km easy",         T),
        ("Easy",      5,  f"Easy run + 4 x 20 s strides (cutback week)",       E),
        ("Intervals", 6,  f"WU/CD + 5 x 800 m @ {I}, 90 s jog recoveries",     I),
        ("Tempo",     7,  f"2 km easy + 4 km @ {T} tempo + 1 km easy",         T),
        ("Easy",      5,  f"Easy recovery run (cutback week)",                 E),
        ("Race pace", 6,  f"WU/CD + 3 x 2 km @ {G} goal-race pace, 90 s jog",  G),
        ("Easy",      5,  f"Easy run + 4 x 20 s strides (taper)",              E),
        ("Shakeout",  4,  f"Easy shakeout, legs fresh for race day",           E),
    ]


def sunday_of_week(week_idx: int) -> date:
    """Sunday (long-run day anchor) for a 1-based training week."""
    return RACE_DATE - timedelta(weeks=(WEEKS - week_idx))


def build_rows():
    paces = derive_paces()
    long_pace = mmss(paces["long"])
    goal_pace = mmss(paces["goal"])
    varied = varied_plan(paces)
    rows = []
    for i in range(1, WEEKS + 1):
        wk_sunday = sunday_of_week(i)
        # long-run day: shift Sunday anchor to the configured LONG_RUN_DAY
        long_date = wk_sunday - timedelta(days=(6 - LONG_RUN_DAY))
        varied_date = wk_sunday - timedelta(days=(6 - VARIED_DAY))
        is_race = (i == WEEKS)
        cut = " (cutback)" if i in CUTBACK else ""

        # Varied run first (earlier in week)
        vlabel, vdist, vwork, vpace = varied[i - 1]
        rows.append({
            "week": i,
            "date": varied_date.isoformat(),
            "day": varied_date.strftime("%a"),
            "run_type": "Varied",
            "workout": f"{vlabel}: {vwork}",
            "distance_km": vdist,
            "target_pace": vpace,
            "notes": "Speed / variety session" + (" — race week" if is_race else ""),
        })

        # Long run
        if is_race:
            rows.append({
                "week": i,
                "date": long_date.isoformat(),
                "day": long_date.strftime("%a"),
                "run_type": "Race",
                "workout": f"HALF MARATHON — target {goal_pace} (goal ~2:10)",
                "distance_km": RACE_DISTANCE_KM,
                "target_pace": goal_pace,
                "notes": "Race day! Start controlled, negative-split if you can.",
            })
        else:
            rows.append({
                "week": i,
                "date": long_date.isoformat(),
                "day": long_date.strftime("%a"),
                "run_type": "Long",
                "workout": f"Long run{cut}",
                "distance_km": LONG_KM[i - 1],
                "target_pace": long_pace,
                "notes": "Keep it steady and easy" + (cut if cut else ""),
            })
    return rows, paces


def main():
    ap = argparse.ArgumentParser(description="Generate the half-marathon plan CSV.")
    ap.add_argument("--out", default="plan.csv")
    args = ap.parse_args()

    rows, paces = build_rows()
    fields = ["week", "date", "day", "run_type", "workout",
              "distance_km", "target_pace", "notes"]
    with open(args.out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)

    total = sum(r["distance_km"] for r in rows)
    print(f"Wrote {args.out}: {len(rows)} runs across {WEEKS} weeks, {total:.0f} km total.")
    print("Paces:  " + "  ".join(f"{k}={mmss(v)}" for k, v in paces.items()))
    print(f"Race:   {rows[-1]['date']} ({rows[-1]['day']}) — {rows[-1]['distance_km']} km")


if __name__ == "__main__":
    main()
