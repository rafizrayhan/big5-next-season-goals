"""Step 2: simple baselines, before any model.

Question: knowing a player's season-1 numbers, how well do we predict his non-penalty goals in season 2?
Each baseline predicts a RATE (non-penalty goals per 90). To compare with real totals, the rate is multiplied by
the minutes he actually played in season 2 (we are predicting how well he scores, not how much he plays).

Baselines
  A  last season's goals per 90           ("he'll do what he did")
  B  last season's npxG per 90            ("he'll score what his chances were worth")
  C  league-and-position average          ("he's an average player for his role")  - a floor every method should beat
Errors are measured on season-2 totals: MAE (average miss in goals) and RMSE (punishes big misses).
"""
import os
from pathlib import Path
os.chdir(Path(__file__).resolve().parents[1])   # run from anywhere: paths below are relative to the repo root
import numpy as np
import pandas as pd


def role(pos):
    p = str(pos)
    return "FW" if p.startswith("FW") else "MF" if p.startswith("MF") else "DF"


def prep(path):
    d = pd.read_csv(path)
    d["role"] = d.pos.map(role)
    d["npg90"] = d.npg / d["min"] * 90
    d["npxg90"] = d.npxg / d["min"] * 90
    d["npg90_next"] = d.npg_next / d.min_next * 90
    return d


def main():
    tr, te = prep("data/pair_train.csv"), prep("data/pair_test.csv")

    # C: average rate by league and role, learned from the training pair's season-2 outcomes
    avg = (tr.groupby(["comp_next", "role"]).apply(lambda g: g.npg_next.sum() / g.min_next.sum() * 90, include_groups=False)
           .rename("avg90").reset_index())


    def score(d, label):
        d = d.merge(avg, left_on=["comp_next", "role"], right_on=["comp_next", "role"], how="left")
        rows = []
        for name, rate in [("A  last season goals/90", d.npg90), ("B  last season npxG/90", d.npxg90),
                           ("C  league + position average", d.avg90)]:
            pred = rate * d.min_next / 90
            err = pred - d.npg_next
            rows.append(dict(baseline=name, MAE=err.abs().mean(), RMSE=np.sqrt((err ** 2).mean()),
                             corr=np.corrcoef(pred, d.npg_next)[0, 1]))
        out = pd.DataFrame(rows).set_index("baseline").round(3)
        print(f"\n{label}  ({len(d)} players, {int(d.npg_next.sum())} non-penalty goals in season 2)")
        print(out.to_string())
        return d


    tr = score(tr, "TRAINING PAIR 2023/24 -> 2024/25")
    te = score(te, "TEST PAIR 2024/25 -> 2025/26")

    # Forwards only: where predicting goals matters most
    for d, label in [(tr, "training"), (te, "test")]:
        f = d[d.role == "FW"]
        a = ((f.npg90 * f.min_next / 90) - f.npg_next).abs().mean()
        b = ((f.npxg90 * f.min_next / 90) - f.npg_next).abs().mean()
        print(f"\nForwards only ({label}, {len(f)} players): MAE goals/90-based {a:.2f} | npxG/90-based {b:.2f}")

    # Do over-performers fall back? Group by season-1 finishing (goals minus npxG per 90)
    print("\nDO PLAYERS WHO OUTSCORED THEIR xG FALL BACK?  (test pair, players with 3+ npxG in season 1)")
    t = te[te.npxg >= 3].copy()
    t["over90"] = t.npg90 - t.npxg90
    t["group"] = pd.qcut(t.over90, 4, labels=["most below xG", "below", "above", "most above xG"])
    g = t.groupby("group", observed=True).agg(players=("player", "size"), s1_goals90=("npg90", "mean"),
                                              s1_npxg90=("npxg90", "mean"), s2_goals90=("npg90_next", "mean"))
    g["change_goals90"] = g.s2_goals90 - g.s1_goals90
    g["s2_minus_s1_npxg90"] = g.s2_goals90 - g.s1_npxg90
    print(g.round(3).to_string())


if __name__ == "__main__":
    main()
