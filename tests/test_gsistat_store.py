"""Tests for scripts/gsistat_store.py (no score-db connection needed)."""

import json
import sys
from collections import namedtuple
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))

import gsistat_store  # noqa: E402

Row = namedtuple('Row', ['statistic', 'iteration', 'value'])
Metric = namedtuple('Metric', ['name', 'level', 'usage', 'value'])


def translate(row):
    return Metric(f'{row.statistic}_x_GSIstage_{row.iteration}', None, None,
                  row.value)


def describe(row):
    return {'long_name': row.statistic, 'measurement_type': 'test',
            'stat_type': row.statistic, 'stage': str(row.iteration),
            'description': {'source': 'unit test'}}


ROWS = [Row('bias', 1, 0.1), Row('bias', 3, 0.05), Row('bias', 1, 0.2)]


def test_metric_types_are_unique_with_json_description():
    bodies = gsistat_store.metric_types(ROWS, translate, describe)

    assert sorted(bodies) == ['bias_x_GSIstage_1', 'bias_x_GSIstage_3']
    body = bodies['bias_x_GSIstage_3']
    assert body['name'] == 'bias_x_GSIstage_3'
    assert body['stage'] == '3'
    assert json.loads(body['description']) == {'source': 'unit test'}


def test_register_missing_only_puts_new_names():
    requests = []

    def handle_request(request):
        requests.append(request)
        return SimpleNamespace(success=True)

    bodies = gsistat_store.metric_types(ROWS, translate, describe)
    registered = gsistat_store.register_missing(
        bodies, {'bias_x_GSIstage_1', 'other'}, handle_request)

    assert registered == ['bias_x_GSIstage_3']
    assert requests == [{'db_request_name': 'metric_types', 'method': 'PUT',
                         'body': bodies['bias_x_GSIstage_3']}]


def test_register_missing_raises_on_failure():
    def handle_request(request):
        return SimpleNamespace(success=False, message='no', errors='db down')

    bodies = gsistat_store.metric_types(ROWS, translate, describe)
    with pytest.raises(RuntimeError, match='bias_x_GSIstage_1'):
        gsistat_store.register_missing(bodies, set(), handle_request)


def test_local_gsistat_is_renamed_for_the_harvesters(tmp_path, monkeypatch):
    monkeypatch.setenv('CYLC_TASK_WORK_DIR', str(tmp_path))
    source = tmp_path / 'gdas.t06z.gsistat'
    source.write_text('log\n')

    path = gsistat_store.local_gsistat(
        str(source), gsistat_store.dt.datetime(2020, 1, 1, 6))

    assert Path(path) == tmp_path / 'gsistats.2020010106_control'
    assert Path(path).read_text() == 'log\n'
