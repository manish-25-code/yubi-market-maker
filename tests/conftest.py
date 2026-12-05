import numpy as np
import pytest

from yubi_mm.scenarios import EpisodePlan


@pytest.fixture
def flat_plan():
    """Value 100 then jumps to 101 at t=1; informed taker always arrives, no noise flow."""
    def make(values, p_inf=1.0, inf_size=4, ext=0.5, noise=0.0):
        v = np.asarray(values, float)
        T = len(v)
        ref = np.concatenate([[v[0]], v[:-1]])
        return EpisodePlan("t", v, ref, np.full(T, noise), np.full(T, p_inf), inf_size, ext, False)
    return make
