import numpy as np

from yubi_mm.cli import _write_log
from yubi_mm.scenarios import SCENARIOS, build_plan, plan_from_csv


def test_all_scenarios_build_finite_paths():
    for spec in SCENARIOS.values():
        p = build_plan(spec, 1500, 1)
        assert len(p.value) == len(p.ref) == 1500
        assert np.isfinite(p.value).all() and np.isfinite(p.ref).all() and (p.value > 0).all()


def test_same_seed_identical_different_seed_differs():
    s = SCENARIOS["calm"]
    assert np.array_equal(build_plan(s, 500, 1).value, build_plan(s, 500, 1).value)
    assert not np.array_equal(build_plan(s, 500, 1).value, build_plan(s, 500, 2).value)


def test_feed_outage_freezes_reference():
    p = build_plan(SCENARIOS["feed_outage"], 1500, 0)
    seg = p.ref[int(0.4 * 1500) + 1:int(0.6 * 1500)]
    assert len(np.unique(seg)) == 1


def test_flash_crash_drops_value():
    p = build_plan(SCENARIOS["flash_crash"], 1500, 0)
    a = int(0.5 * 1500)
    assert p.value[a + 10] < p.value[a - 1] - 4.0


def test_spoof_flag_only_where_intended():
    assert SCENARIOS["spoofing"].spoof and SCENARIOS["combined_stress"].spoof and not SCENARIOS["calm"].spoof


def test_csv_replay_roundtrip(tmp_path):
    p = tmp_path / "x.csv"
    _write_log([dict(tick=i, true_value=100 + 0.01 * i) for i in range(50)], str(p))
    plan = plan_from_csv(str(p))
    assert len(plan.value) == 50 and plan.value[-1] == np.float64(100.49)
