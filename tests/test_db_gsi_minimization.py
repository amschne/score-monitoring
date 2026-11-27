"""Tests for the GSI minimization alerts in scripts/db_gsi_minimization.py."""

import sys
from collections import namedtuple
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))

import db_gsi_minimization  # noqa: E402

Stat = namedtuple('Stat', 'outer_loop statistic value')


def test_minimization_alerts(monkeypatch):
    data = [Stat(1, 'probable_error', 0), Stat(1, 'penalty_increase', 0),
            Stat(2, 'probable_error', 1), Stat(2, 'small_steps', 3)]
    assert db_gsi_minimization.minimization_alerts(data) == [
        'GSI minimization probable error in outer loop 2']

    calls = []
    monkeypatch.setattr(db_gsi_minimization.subprocess, 'run',
                        lambda args, check: calls.append(args))
    monkeypatch.setenv('CYLC_WORKFLOW_ID', 'w/run1')
    monkeypatch.setenv('CYLC_TASK_JOB', '2023010306/store_data_gsi_minimization/01')
    db_gsi_minimization.cylc_warning('problem')
    assert calls == [['cylc', 'message', '--', 'w/run1',
                      '2023010306/store_data_gsi_minimization/01', 'WARNING:problem']]
