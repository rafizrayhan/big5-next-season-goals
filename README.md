# Goals or xG: which one predicts next season?

If you want to know how many goals a player will score next season, should you look at his goals or his expected goals (xG) from this season?

This project tests it on every outfield player in the Big 5 European leagues with 900+ minutes in back-to-back seasons. A model learns from **2023/24 to 2024/25**, then predicts **2025/26** non-penalty goals for **940 players it has never seen**.

![Cover](out/page_1.png)

## Findings

| # | Finding | Key numbers (test season 2025/26) |
|---|---|---|
| 1 | **xG beats goals** | Average miss per player: 1.38 goals using last season's npxG per 90, 1.65 using last season's goals per 90 (16% smaller). Goals are barely better than assuming every player is average for his league and position (1.71) |
| 2 | **Trust xG about four times more** | When a model weights both, 79% of the weight goes on npxG and 21% on goals |
| 3 | **Hot finishers come back to earth** | The quarter of players who most outscored their xG in 2024/25 fell from 0.48 to 0.30 non-penalty goals per 90, close to their xG (0.33). The unluckiest quarter improved from 0.23 to 0.27 |
| 4 | **More complex models add little** | Adding age, position and league, a Poisson regression or a random forest changes the miss by at most 0.03 goals. Age made no difference once xG was known (p = 0.44) |
| 5 | **A simple rule matches the best model** | Add 600 minutes of an average player for his position to every season before working out xG per 90. It pulls small samples towards normal and cuts the miss to 1.35 |

78% of the 940 players were predicted within 2 goals (53% of forwards).

## Method

**Data.** FBref season tables (Opta xG) for the Big 5 leagues, from Kaggle:

| Season | Kaggle dataset | Has npxG | Has shots |
|---|---|---|---|
| 2023/24 | [2023-2024 Big 5 European Soccer Player Statistics](https://www.kaggle.com/datasets/mamounkabbaj/2023-2024-big-5-european-soccer-player-statistics) | ✓ | ✗ |
| 2024/25 | [Football Players Stats (2024-2025)](https://www.kaggle.com/datasets/hubertsidorowicz/football-players-stats-2024-2025) | ✓ | ✓ |
| 2025/26 | [Football Players Stats (2025-2026)](https://www.kaggle.com/datasets/hubertsidorowicz/football-players-stats-2025-2026) | ✗ (FBref lost its Opta data) | ✓ |

2025/26 only needs goals and minutes, because it is the season being predicted. Shots are not used, as the 2023/24 file has none.

**Cleaning.**
- Goals are non-penalty goals (goals minus penalties scored).
- A player who moved clubs mid-season has one row per club; those rows are summed.
- Players are matched across seasons by name and birth year. One name clashed: two different Portuguese players called Vitinha, both born in 2000. He is dropped.
- Goalkeepers are left out.
- Some club names are written differently in the two hubertsidorowicz files (e.g. "Paris S-G" and "Paris Saint-Germain"); step 4 maps them so a renamed club isn't counted as a transfer.

**Train and test.**

| Pair | Input season | Season predicted | Players | Used for |
|---|---|---|---|---|
| Training | 2023/24 | 2024/25 | 957 | fitting the models, choosing the 600 minutes |
| Test | 2024/25 | 2025/26 | 940 | judging the models (never seen during fitting) |

**What is predicted.** Each method predicts a *rate*, non-penalty goals per 90. It is multiplied by the minutes the player actually played next season, so the test measures how well a player scores, not how much he plays.

**Methods compared** (average miss on the test season, in goals per player):

| Method | Miss |
|---|---|
| League and position average | 1.71 |
| Last season's goals per 90 | 1.65 |
| Last season's npxG per 90 | 1.38 |
| Goals and npxG blended (weighted least squares) | 1.38 |
| + age, age², position, league | 1.36 |
| Poisson regression, same inputs, minutes as exposure | 1.35 |
| Random forest (500 trees, same inputs) | 1.40 |
| npxG + 600 minutes of a position-average player | 1.35 |

**The 600-minute rule.** npxG per 90 = (npxG + average npxG per 90 for his position × 600 / 90) ÷ (minutes + 600) × 90. The 600 was chosen on the training pair only, from 0, 300, 600, 900, 1,200, 1,800 and 2,400.

**Top-12 page.** The 12 players shown are the ones the model expected to score most, chosen before looking at results. Picking 2025/26's top scorers instead would guarantee they beat their predictions.

## Limitations

- **One test season.** The results are tendencies, not certainties.
- **Season totals only.** There's no match-level data, so injuries, role changes and moves are invisible to the model. Kane (26 non-penalty goals against 12 predicted) and Kean (6 against 13) are examples.
- **Different scrapes.** The three seasons come from two Kaggle authors with different column names. Both are FBref data, and the key totals were spot-checked against well-known players.
- **xG is FBref's (Opta) model.** Other providers' xG would give slightly different numbers.

## Reproduce

Download the three CSVs from the Kaggle links above into `data/raw/` and name them `p2324.csv`, `p2425.csv` and `p2526.csv`. Then run:

```
pip install -r requirements.txt
playwright install chromium

python src/step1_data.py        # tidy seasons, match players, build the two pairs
python src/step2_baselines.py   # the three simple guesses, hot finishers
python src/step3_models.py      # blended, context and Poisson models
python src/step4_players.py     # real players, biggest misses, random forest
python src/step5_numbers.py     # every number used on the pages -> data/page_numbers.json
python src/step5_pages.py       # the 7 pages and the PDF -> out/
python src/checks.py            # independent cross-check (29 checks)
```

`checks.py` rebuilds the key numbers straight from the raw files with separate code and checks them against the pipeline and against the text on the pages.

## Files

| Path | Contents |
|---|---|
| `data/players_by_season.csv` | One row per player per season |
| `data/pair_train.csv`, `data/pair_test.csv` | Matched players, 900+ minutes in both seasons |
| `data/test_predictions.csv` | Test-season predictions from each model |
| `data/page_numbers.json` | Every number shown on the pages |
| `out/page_1.png` to `out/page_7.png`, `out/Goals_or_xG_Next_Season.pdf` | The carousel |
| `fonts/` | Big Shoulders Display and Figtree (SIL Open Font Licence) |

The raw Kaggle files are not included (`data/raw/*.csv` is in `.gitignore`).

Rafiz Rayhan · [GitHub](https://github.com/rafizrayhan) · [LinkedIn](https://www.linkedin.com/in/rafiz-rayhan)
