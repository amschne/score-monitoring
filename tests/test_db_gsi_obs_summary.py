"""Dry-run test for scripts/db_gsi_obs_summary.py; needs score-hv with the
gsi_obs_summary harvester and score-db with the gsi_obs_summary translator."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))

hv_registry = pytest.importorskip('score_hv.hv_registry')
translators = pytest.importorskip('score_db.hv_translator_registry')
if ('gsi_obs_summary' not in hv_registry.harvester_registry
        or 'gsi_obs_summary' not in translators.translator_registry):
    pytest.skip('needs the gsi_obs_summary harvester and translator',
                allow_module_level=True)

import db_gsi_obs_summary  # noqa: E402

GSISTAT = """\
 number of    wind obs that failed gross test =      7 nonlin qc test =      2
 type uv      jiter   1 nread      3000 nkeep    2500 num    4000
 type uv      pen=  4.000000000000000000E+03 qcpen=  3.900000000000000000E+03 r=       1.00000 qcr=      0.975000
 type uv      jiter   3 nread      3000 nkeep    2500 num    4000
 type uv      pen=  3.000000000000000000E+03 qcpen=  2.900000000000000000E+03 r=      0.750000 qcr=      0.725000
"""


def test_dry_run(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv('CYLC_TASK_WORK_DIR', str(tmp_path))
    gsistat = tmp_path / 'gdas.t06z.gsistat'
    gsistat.write_text(GSISTAT)

    rows = db_gsi_obs_summary.main(['20200101T06', '.env-example',
                                    '--gsistat', str(gsistat), '--dry-run'])

    printed = capsys.readouterr().out
    assert 'nassim_obs_summary_uv_GSIstage_1 None None 4000.0' in printed
    assert 'penalty_obs_summary_uv_GSIstage_3 None None 3000.0' in printed
    assert db_gsi_obs_summary.describe(rows[0])['obs_platform'] == 'uv'
