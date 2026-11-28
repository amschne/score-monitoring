"""Dry-run test for scripts/db_gsi_ozone.py; needs score-hv with the gsi_ozone
harvester and score-db with the gsi_ozone translator."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))

hv_registry = pytest.importorskip('score_hv.hv_registry')
translators = pytest.importorskip('score_db.hv_translator_registry')
if ('gsi_ozone' not in hv_registry.harvester_registry
        or 'gsi_ozone' not in translators.translator_registry):
    pytest.skip('needs the gsi_ozone harvester and translator',
                allow_module_level=True)

import db_gsi_ozone  # noqa: E402

# statsoz.f90 formats 850, 100, 1102, 1109 and 1115
GSISTAT = """\
OUTER ITERATION jiter=    1
ozone total   penalty_all=        300.000000000000000
ozone total qcpenalty_all=        290.000000000000000
    1   0 omi_aura               5000      7    6.000  2.8000E+02  2.7800E+02  2.0000E+00  1.1000E+00  5.0000E+00  4.0000E+00 
    it     sat        inst       # read    # keep   # assim  penalty       cpen      qcpen       qcfail
o-g 01 oz aura        omi             9000      5000      5000          280        0.056          270        3
"""


def test_dry_run(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv('CYLC_TASK_WORK_DIR', str(tmp_path))
    gsistat = tmp_path / 'gdas.t06z.gsistat'
    gsistat.write_text(GSISTAT)

    rows = db_gsi_ozone.main(['20200101T06', '.env-example',
                              '--gsistat', str(gsistat), '--dry-run'])

    printed = capsys.readouterr().out
    assert 'bias_ozone_omi_aura_GSIstage_1 0 asm 2.0' in printed
    assert 'nassim_ozone_summary_omi_aura_GSIstage_1 None None 5000' in printed
    assert 'penalty_ozone_total_GSIstage_1 None None 300.0' in printed
    level = next(row for row in rows if row.record == 'level')
    assert db_gsi_ozone.describe(level)['obs_platform'] == 'omi_aura'
