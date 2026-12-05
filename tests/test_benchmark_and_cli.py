import json
import os
import re
import subprocess
import sys

from yubi_mm.benchmark import CANDIDATE, run_benchmark
from yubi_mm.cli import main
from yubi_mm.report import adversarial_gates
from yubi_mm.types import MarketConfig

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_candidate_respects_limits_and_beats_naive_baseline_risk_in_crash():
    rep = run_benchmark([0, 1, 2, 3], MarketConfig(horizon=1500), scenarios=["flash_crash", "feed_outage"])
    for sc, d in rep["scenarios"].items():
        assert d[CANDIDATE]["max_abs_pos"] <= 50
        assert d[CANDIDATE]["mean_max_dd"] < d["fixed_spread"]["mean_max_dd"]
        assert d[CANDIDATE]["mean_pnl"] > 0


def test_cli_all_end_to_end(tmp_path):
    out, data = tmp_path / "rep", tmp_path / "data"
    code = main(["all", "--seeds", "3", "--horizon", "800", "--out", str(out), "--data-dir", str(data)])
    assert code in (0, 1)       # gates may legitimately differ at tiny sample sizes; must not crash
    for f in ("benchmark.json", "benchmark.md", "results_by_seed.csv", "charts/pnl_by_scenario.png",
              "charts/flash_crash_quotes_inventory.png"):
        assert (out / f).exists(), f
    assert (data / "sample_market_data.csv").exists()
    assert json.load(open(out / "benchmark.json"))["scenarios"]["calm"][CANDIDATE]


def test_submission_md_under_800_words():
    p = os.path.join(ROOT, "SUBMISSION.md")
    words = re.findall(r"\S+", open(p, encoding="utf-8").read())
    assert 0 < len(words) < 800, len(words)


def test_required_files_present():
    for f in ("README.md", "SUBMISSION.md", "Dockerfile", "requirements.txt", "pyproject.toml", "run_all.sh", "Makefile"):
        assert os.path.exists(os.path.join(ROOT, f)), f
