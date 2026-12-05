# yubi-market-maker

An adaptive passive market-making strategy, a deterministic exchange simulator, adversarial scenarios, and a benchmark/report harness — runnable end-to-end with one command.

> **Read this first — specification status.** The official Yubi assignment text was not available when this project was built, so **no official API, tournament protocol, scoring rule, or result is used or claimed.** Everything below is built against *documented assumptions* (see [Assumptions](#simulator-model-assumptions)). The strategy interface is isolated behind a small adapter boundary (`src/yubi_mm/types.py`, `src/yubi_mm/strategies/base.py`) so it can be adapted to the official interface (see [Adapting to the official spec](#adapting-to-the-official-spec)).
>
> All benchmark numbers are from the **self-built simulator** and are not evidence of performance in any real or official environment.

## Quick start

**Requirements:** Python 3.11 recommended.

### 1. Create and activate a virtual environment

Windows PowerShell:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Linux/macOS:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
```

### 2. Install pinned dependencies

```bash
python -m pip install -r requirements-lock.txt
python -m pip install -e . --no-deps
```

The `requirements-lock.txt` file specifies exact package versions for reproducible installation.

### 3. Run the complete project

```bash
python -m yubi_mm all
```

This runs the automated tests, simulations, benchmark, report generation, and adversarial acceptance gates.

The complete workflow takes approximately 15 seconds on the development machine, within the 3-minute execution budget.

### Outputs

| Path | Content |
|---|---|
| `data/sample_market_data.csv` | Tick log of the candidate in `combined_stress` (seed 0) |
| `reports/benchmark.md` / `.json` | Per-scenario benchmark statistics |
| `reports/results_by_seed.csv` | Raw per-episode results |
| `reports/charts/*.png` | PnL, drawdown, equity curves, and crash quoting/inventory |

### Other commands

```bash
python -m yubi_mm simulate --scenario flash_crash --seed 3 --out data/ep.csv
python -m yubi_mm replay --data data/sample_market_data.csv
python -m yubi_mm adversarial
python -m yubi_mm benchmark --seeds 50
python -m pytest -v
```

### Docker

```bash
docker build -t yubi-market-maker .
docker run --rm -v "$PWD/reports:/app/reports" yubi-market-maker
```

The container runs `./run_all.sh` (tests, then the complete workflow).

**Note:** The Dockerfile was written but could not be built in the development environment because no Docker daemon was available. The native workflow and dependency installation were verified in a fresh Python 3.11 virtual environment.

## What is in the box

```text
src/yubi_mm/
    types.py             MarketConfig, Quote, Fill, MarketState (adapter boundary)
    exchange.py          Matching engine and episode runner
    scenarios.py         10 seeded scenarios and CSV replay
    strategies/
        adaptive.py      AdaptiveMM — candidate strategy
        baselines.py     FixedSpreadMM, SkewMM
        adversary.py     Spoofer (phantom liquidity)
    benchmark.py          Benchmark harness
    report.py             Report generation
    charts.py             Benchmark charts
    cli.py                Command-line interface

tests/                    43 automated tests
scripts/tune.py           Parameter search
data/                     Sample market data
reports/                  Benchmark results and charts

requirements.txt          Project dependencies
requirements-dev.txt      Development dependencies
requirements-lock.txt     Exact pinned package versions
Dockerfile                Container configuration
run_all.sh                End-to-end execution script
Makefile                  Common development commands
README.md                 Project documentation
SUBMISSION.md             Assignment submission document
```

## Simulator model (assumptions)

- One instrument, discrete ticks (1500 per episode), tick size 0.01, starting value 100.
- Hidden true value follows a random walk (sigma 0.02 per tick) with scenario-specific regimes. Strategies **never** see it; they see a noisy (0.005), one-tick-lagged **reference feed**, the public top of book, the public trade tape, and their own fills.
- Every tick, each participant reposts one bid and one ask (size <= 10; hard position limit 50 enforced by the exchange). Price priority is used; equal prices share fills pro-rata by size.
- Flow consists of Poisson noise takers (random side) plus *informed* takers who know the new value and sweep any quote on the wrong side of it (adverse selection). An exogenous deep book at +/-0.15 around the lagged value bounds how wide a maker can quote and still trade.
- Final PnL is marked to the true value. Phantom quotes are displayed but never matched.

## Strategy: `AdaptiveMM`

- **Fair value:** Reference feed, nudged by signed public flow and a hard-capped book-imbalance term (spoofed size can move it less than half a tick; tested).
- **Spread:** Base spread plus volatility and toxicity adjustments. Volatility is an asymmetric EWMA (fast increase, slower decrease); toxicity is an EWMA of adverse three-tick post-fill markouts.
- **Inventory:** Nonlinear reservation-price skew, size taper, and a side switched off at a *soft* limit (18), well inside the hard limit (50).
- **Feed health:** An exact-repeat reference is treated as stale; uncertainty grows approximately with the square root of feed age. All quotes are pulled after 120 stale ticks.
- **Regime/kill switch:** Large reference-price jumps widen spreads temporarily. An estimated-drawdown breach triggers wider/smaller quotes for a cooldown. Corrupt (NaN or <= 0) reference prices cause the strategy to stand down.

## Results (20 seeds x 10 scenarios, seeds 0–19)

All results below come from the self-built simulator.

Average over scenarios:

**adaptive_mm: 73.8 PnL / 7.3 mean maximum drawdown**

| Participant | Mean PnL | Mean max drawdown | Seed wins |
|---|---:|---:|---:|
| adaptive_mm | 73.8 | 7.3 | 133 |
| fixed_spread | 51.2 | 61.1 | 51 |
| simple_skew | 23.8 | 12.6 | 8 |
| bg_mm_tight | 5.1 | 40.3 | 5 |
| bg_mm_wide | 0.2 | 15.7 | 3 |

### Per-scenario results

| Scenario | Adaptive PnL (+/- std) | Adaptive DD | Fixed-spread PnL (+/- std) | Fixed DD | Adaptive wins / 20 |
|---|---:|---:|---:|---:|---:|
| calm | 89.0 +/- 7.8 | 1.8 | 41.6 +/- 30.1 | 23.9 | 19 |
| high_vol | 59.8 +/- 12.0 | 11.5 | 83.5 +/- 66.0 | 52.6 | 6 |
| toxic_flow | 90.2 +/- 4.4 | 1.5 | 41.9 +/- 27.3 | 23.0 | 20 |
| flash_crash | 84.7 +/- 10.1 | 12.8 | 57.8 +/- 106.8 | 150.3 | 10 |
| trend | 89.7 +/- 9.4 | 2.8 | 36.4 +/- 61.1 | 74.1 | 15 |
| jumps | 53.5 +/- 15.3 | 9.5 | 78.4 +/- 72.4 | 61.2 | 5 |
| liquidity_drought | 67.8 +/- 5.0 | 2.4 | 44.1 +/- 26.8 | 24.5 | 17 |
| feed_outage | 66.3 +/- 8.1 | 7.9 | 26.8 +/- 36.0 | 44.6 | 17 |
| spoofing | 88.8 +/- 7.8 | 1.8 | 41.3 +/- 30.0 | 24.1 | 18 |
| combined_stress | 47.8 +/- 18.4 | 21.2 | 60.0 +/- 100.7 | 132.7 | 6 |

**Honest reading:** The candidate does **not** win on raw PnL everywhere. The naive fixed-spread bot earns more in `high_vol`, `jumps`, and `combined_stress`, but reaches the position limit (50) and experiences substantially higher drawdown and variability. Under these simulator assumptions, the candidate trades some upside for tighter inventory and drawdown control.

`python -m yubi_mm adversarial` enforces four **self-defined** gates:

1. Position limit is never exceeded in any tested scenario or seed.
2. Mean PnL is positive in every scenario.
3. Worst-seed maximum drawdown is below 100 in every scenario.
4. Mean drawdown is lower than `fixed_spread` in every scenario except calm-type scenarios.

All four gates pass. They are regression guards, not independent validation.

## Methodology caveats

- The benchmark uses the same simulator in which the strategy was tuned (tuning seeds >= 1000; evaluation seeds 0–19). Held-out *seeds* do not remove model risk: results say little about markets that differ from these assumptions.
- Two design changes (soft inventory limit and stale-feed pull rule) were made after seeing evaluation-seed results — a mild leak. The tuning objective was changed to include drawdown after the first evaluation showed a tail-risk problem.
- Baselines are simple by construction; beating them is a weak claim.
- No latency, queue position, fees, multi-level books, or market impact are modelled.

## Limitations

- Official interface, protocol, and scoring rules are unknown. The simulator supports single-instrument, single-level quoting only.
- Docker image build has not been verified in the authoring environment.
- Parameters come from a coarse random search (75 configurations, four tuning seeds), not a proven optimum.
- Benchmark results are simulator-specific and should not be interpreted as real-market performance.

## Adapting to the official spec

1. Replace `MarketState`, `Quote`, and `Fill` in `types.py` with the official message types.
2. Write a thin wrapper in `strategies/` mapping official callbacks to `AdaptiveMM.on_tick`.
3. Keep the `adaptive.py` logic and remap its inputs (`ref_price`, public book, trades, own fills).
4. Re-run the test and benchmark workflow; retune with `scripts/tune.py` if the official market dynamics differ.

## Uploading to GitHub

```bash
unzip yubi-market-maker.zip
cd yubi-market-maker

git init
git add .
git commit -m "Initial commit: yubi market maker"

git branch -M main
git remote add origin https://github.com/<YOUR-USERNAME>/<YOUR-REPO>.git
git push -u origin main
```

Create an empty GitHub repository before adding the remote.

