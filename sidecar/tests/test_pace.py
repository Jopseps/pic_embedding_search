"""Rate and ETA come from recent, finished work, with pauses taken out."""

from __future__ import annotations

from picsearch import pace as pace_mod
from picsearch.pace import Pace


class Clock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


def test_rate_is_zero_until_there_is_something_to_measure():
    clock = Clock()
    p = Pace(clock)
    p.tick(0)
    assert p.rate == 0.0
    clock.now += 0.2                      # under MIN_SPAN: two samples, not a measurement
    p.tick(5)
    assert p.rate == 0.0
    assert p.eta(100) == 0.0              # unknown rate shows no ETA, never a wrong one


def test_rate_and_eta_follow_finished_work():
    clock = Clock()
    p = Pace(clock)
    p.tick(0)
    for done in range(10, 101, 10):
        clock.now += 1.0
        p.tick(done)
    assert abs(p.rate - 10.0) < 0.01
    assert abs(p.eta(50) - 5.0) < 0.1


def test_a_pause_does_not_lower_the_rate():
    clock = Clock()
    p = Pace(clock)
    p.tick(0)
    clock.now += 5.0
    p.tick(50)
    clock.now += 600.0                    # ten minutes paused
    p.idle(600.0)
    clock.now += 5.0
    p.tick(100)
    assert abs(p.rate - 10.0) < 0.01


def test_old_work_leaves_the_window():
    """A fast start must not keep promising a fast finish."""
    clock = Clock()
    p = Pace(clock)
    p.tick(0)
    done = 0
    for _ in range(10):                   # 10 s at 100/s
        clock.now += 1.0
        done += 100
        p.tick(done)
    for _ in range(int(pace_mod.WINDOW) + 5):   # then slow: 1/s for longer than the window
        clock.now += 1.0
        done += 1
        p.tick(done)
    assert p.rate < 2.0


def test_many_ticks_stay_bounded():
    """A skip pass ticks thousands of times a second."""
    clock = Clock()
    p = Pace(clock)
    p.tick(0)
    for k in range(1, 50_000):
        clock.now += 0.0005
        p.tick(k)
    assert len(p._samples) < 1000
    assert p.rate > 1000


def test_due_fires_at_most_every_half_second():
    clock = Clock()
    p = Pace(clock)
    assert p.due() is True
    clock.now += 0.1
    assert p.due() is False
    clock.now += pace_mod.EMIT_EVERY
    assert p.due() is True
