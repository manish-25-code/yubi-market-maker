"""Random-search tuning of AdaptiveParams on TUNING seeds (>=1000); evaluation uses seeds 0..N-1.
Objective: mean over scenarios of (mean_pnl - 0.5*std_pnl - 0.5*worst_max_drawdown)."""
import argparse, json, random, time
from dataclasses import asdict
from yubi_mm.benchmark import run_benchmark, CANDIDATE
from yubi_mm.strategies import AdaptiveMM, AdaptiveParams

SPACE = dict(
    base_half=[0.005, 0.01, 0.015, 0.02, 0.03],
    vol_mult=[0.8, 1.0, 1.25, 1.5, 2.0],
    tox_mult=[0.5, 1.0, 1.5, 2.5],
    inv_skew=[0.001, 0.0025, 0.004, 0.006],
    base_size=[3, 4, 5, 6, 8],
    sig_up=[0.2, 0.35],
    sig_down=[0.03, 0.06, 0.1],
    dd_limit=[15.0, 30.0, 60.0],
    soft_limit=[12, 18, 25, 35],
)

def objective(rep):
    s = rep["scenarios"]
    return sum(d[CANDIDATE]["mean_pnl"] - 0.5 * d[CANDIDATE]["std_pnl"] - 0.5 * d[CANDIDATE]["worst_max_dd"]
               for d in s.values()) / len(s)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=40)
    ap.add_argument("--seeds", type=int, default=4)
    ap.add_argument("--rng", type=int, default=0)
    a = ap.parse_args()
    r = random.Random(a.rng)
    seeds = list(range(1000, 1000 + a.seeds))
    best = (-1e9, None)
    t0 = time.time()
    for i in range(a.n):
        kw = {k: r.choice(v) for k, v in SPACE.items()}
        if i == 0:
            kw = {}
        p = AdaptiveParams(**kw)
        rep = run_benchmark(seeds, candidate_factory=lambda p=p: AdaptiveMM(p))
        j = objective(rep)
        if j > best[0]:
            best = (j, kw)
        print(f"{i:3d} J={j:8.2f} best={best[0]:8.2f} {kw}", flush=True)
    print("BEST", json.dumps(best[1]), best[0], f"{time.time()-t0:.0f}s")

if __name__ == "__main__":
    main()
