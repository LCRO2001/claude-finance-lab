from __future__ import annotations

import pytest

from finlab.stats import cohen_kappa, mcnemar_exact, wilson_interval


def test_wilson_interval_known_values() -> None:
    low, high = wilson_interval(5, 10)
    assert low == pytest.approx(0.2366, abs=1e-4)
    assert high == pytest.approx(0.7634, abs=1e-4)
    assert wilson_interval(0, 10)[0] == 0.0
    assert wilson_interval(10, 10)[1] == pytest.approx(1.0)
    assert wilson_interval(10, 10)[0] == pytest.approx(0.7225, abs=1e-4)


def test_wilson_interval_rejects_bad_input() -> None:
    with pytest.raises(ValueError):
        wilson_interval(1, 0)
    with pytest.raises(ValueError):
        wilson_interval(11, 10)


def test_mcnemar_exact() -> None:
    assert mcnemar_exact(0, 0) == 1.0
    assert mcnemar_exact(0, 5) == pytest.approx(0.0625)
    assert mcnemar_exact(3, 3) == 1.0
    assert mcnemar_exact(1, 9) == pytest.approx(0.021484375)


def test_cohen_kappa() -> None:
    assert cohen_kappa(["pass", "fail", "pass"], ["pass", "fail", "pass"]) == 1.0
    rater_a = ["pass", "pass", "fail", "fail"]
    rater_b = ["pass", "fail", "pass", "fail"]
    assert cohen_kappa(rater_a, rater_b) == pytest.approx(0.0)
    with pytest.raises(ValueError):
        cohen_kappa(["pass"], [])
