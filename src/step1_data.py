"""Step 1: one tidy table per season (Big 5, FBref via Kaggle), then match players across seasons.

Season files
  2023/24  p2324.csv  (mamounkabbaj)        goals, penalties, xG, npxG, minutes, age   - no shots
  2024/25  p2425.csv  (hubertsidorowicz)    goals, penalties, xG, npxG, shots, minutes, age
  2025/26  p2526.csv  (hubertsidorowicz)    goals, penalties, shots, minutes, age      - no xG (FBref lost Opta data)

A player who moved clubs mid-season has one row per club: rows are summed per player (name + birth year).
Club, league and position come from the club where he played the most minutes.
Name + birth year collisions were checked (rows summing to more than 38 league matches): only "Vitinha" (two
different Portuguese players born in 2000) is ambiguous, so he is dropped. Donyell Malen (39 matches in 2025/26)
is a genuine mid-season transfer and is kept.
"""
import os
from pathlib import Path
os.chdir(Path(__file__).resolve().parents[1])   # run from anywhere: paths below are relative to the repo root
import pandas as pd

LEAGUE = {"eng Premier League": "Premier League", "es La Liga": "La Liga", "it Serie A": "Serie A",
          "de Bundesliga": "Bundesliga", "fr Ligue 1": "Ligue 1"}


def tidy(path, season, cols):
    d = pd.read_csv(path, low_memory=False).rename(columns=cols)
    d = d[d.comp.isin(LEAGUE)].copy()
    d["comp"] = d.comp.map(LEAGUE)
    d["born"] = pd.to_numeric(d.born, errors="coerce")
    d = d.dropna(subset=["born"])
    # two different players called Vitinha, both born in 2000 (PSG and Genoa): name + birth year can't tell them apart
    d = d[d.player != "Vitinha"]
    d["born"] = d.born.astype(int)
    for c in ["min", "gls", "pk", "npxg", "sh"]:
        if c in d:
            d[c] = pd.to_numeric(d[c], errors="coerce").fillna(0)
    d["npg"] = d.gls - d.pk
    main = d.sort_values("min", ascending=False).drop_duplicates(["player", "born"])[["player", "born", "squad", "comp", "pos"]]
    agg = {c: "sum" for c in ["min", "gls", "pk", "npg", "npxg", "sh"] if c in d}
    out = d.groupby(["player", "born"], as_index=False).agg(agg).merge(main, on=["player", "born"])
    out["season"] = season
    out["age"] = int(season[:4]) - out.born          # age at the start of the season (same rule for every file)
    return out


s1 = tidy("data/raw/p2324.csv", "2023/24", {"Player": "player", "Year_Born": "born", "Squad": "squad", "Competition": "comp",
                                   "Position": "pos", "Playing Time_Min": "min", "Performance_Gls": "gls",
                                   "Performance_PK": "pk", "Expected_npxG": "npxg"})
s2 = tidy("data/raw/p2425.csv", "2024/25", {"Player": "player", "Born": "born", "Squad": "squad", "Comp": "comp", "Pos": "pos",
                                   "Min": "min", "Gls": "gls", "PK": "pk", "npxG": "npxg", "Sh": "sh"})
s3 = tidy("data/raw/p2526.csv", "2025/26", {"Player": "player", "Born": "born", "Squad": "squad", "Comp": "comp", "Pos": "pos",
                                   "Min": "min", "Gls": "gls", "PK": "pk", "Sh": "sh"})
allp = pd.concat([s1, s2, s3], ignore_index=True)
allp.to_csv("data/players_by_season.csv", index=False)

print("SEASON CHECKS")
for s in (s1, s2, s3):
    lg = s.groupby("comp").agg(players=("player", "size"), np_goals=("npg", "sum"), pens=("pk", "sum"))
    print(f"\n{s.season.iloc[0]}: {len(s)} players | max minutes {int(s['min'].max())} | "
          f"np goals {int(s.npg.sum())} | npxG {s.npxg.sum() if 'npxg' in s else float('nan'):.0f}")
    print(lg.to_string())


def pair(a, b, label, min_min=900):
    m = a.merge(b, on=["player", "born"], suffixes=("", "_next"))
    both = m[(m["min"] >= min_min) & (m["min_next"] >= min_min) & ~m.pos.str.startswith("GK")]
    print(f"\n{label}: {len(a)} players in season 1, {len(m)} found in season 2, "
          f"{len(both)} with {min_min}+ minutes in both (outfield only)")
    return both


p1 = pair(s1, s2, "PAIR 2023/24 -> 2024/25 (training)")
p2 = pair(s2, s3, "PAIR 2024/25 -> 2025/26 (test)")
p1.to_csv("data/pair_train.csv", index=False)
p2.to_csv("data/pair_test.csv", index=False)

# a few sanity checks against well-known players
print("\nSPOT CHECKS (np goals, npxG, minutes)")
for name in ["Harry Kane", "Erling Haaland", "Kylian Mbappé", "Mohamed Salah", "Robert Lewandowski"]:
    r = allp[allp.player == name][["season", "squad", "min", "gls", "pk", "npg", "npxg"]]
    print(f"\n{name}\n{r.to_string(index=False)}")
