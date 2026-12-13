import numpy as np
import pytest

from sikarisk import CRISIS_2025_26, NORMAL_SEASON, Params, draw, grade, losses, recommend_rate, settle, summarize


def test_no_risk_means_no_loss():
    p = Params(mean_delay_days=30, sigma=0.0, default_prob=0.0, decay_per_month=0.0, bank_rate=0.0)
    loss = losses(p, draw(p, n=1000), advance_rate=0.9)
    assert np.all(loss == 0)


def test_lognormal_mean_matches_input():
    p = Params(mean_delay_days=60, default_prob=0.0)
    d = draw(p, n=200_000, seed=1)
    assert d.delay_days.mean() == pytest.approx(60, rel=0.01)


def test_loss_rises_with_advance_rate():
    p = CRISIS_2025_26
    d = draw(p, n=5000)
    means = [summarize(losses(p, d, r)).mean for r in (0.3, 0.5, 0.7, 0.9)]
    assert means == sorted(means)


def test_same_seed_same_answer():
    assert recommend_rate(NORMAL_SEASON, draw(NORMAL_SEASON, seed=7)) == recommend_rate(
        NORMAL_SEASON, draw(NORMAL_SEASON, seed=7)
    )


def test_recommended_rate_meets_limit():
    d = draw(NORMAL_SEASON)
    r = recommend_rate(NORMAL_SEASON, d)
    assert 0.1 <= r <= 0.9
    assert summarize(losses(NORMAL_SEASON, d, r)).mean <= 0.005


def test_crisis_allows_less_than_normal():
    assert recommend_rate(CRISIS_2025_26) < recommend_rate(NORMAL_SEASON)


def test_wet_beans_get_a_lower_rate():
    dry = Params(moisture_pct=7.0)
    wet = Params(moisture_pct=9.5)
    assert recommend_rate(wet) <= recommend_rate(dry)


def test_grades_order():
    assert grade(NORMAL_SEASON) < grade(CRISIS_2025_26)  # "A" sorts before "E"


def test_settlement_example():
    # 910 kg at 1,200 CFA/kg, 70% advance, 48 days at 12% a year
    s = settle(lot_value=1_092_000, advance=764_400, days=48, bank_rate=0.12)
    assert round(s["interest"]) == 12_063
    assert round(s["balance"]) == 315_537


def test_bad_inputs_rejected():
    with pytest.raises(ValueError):
        Params(default_prob=1.5)
    with pytest.raises(ValueError):
        losses(NORMAL_SEASON, draw(NORMAL_SEASON, n=10), advance_rate=0)
