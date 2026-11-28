"""Dry-run test for scripts/db_gsi_obs_fit_totals.py; needs score-hv with the
gsi_obs_fit_totals harvester and score-db (gsi_conventional_obs translator)."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))

hv_registry = pytest.importorskip('score_hv.hv_registry')
pytest.importorskip('score_db.hv_translator_registry')
if 'gsi_obs_fit_totals' not in hv_registry.harvester_registry:
    pytest.skip('needs the gsi_obs_fit_totals harvester',
                allow_module_level=True)

import db_gsi_obs_fit_totals  # noqa: E402

# dtast.f90 formats 701/702 (sst) and 701/702 (psfc, not stored by this task)
GSISTAT = """\
 current fit of conventional sst data, ranges in K
 o-g it obs     use typ styp     count       bias        rms       cpen      qcpen
 o-g 01 sst     asm 181 0000       400  2.000E-01  5.000E-01  1.000E+00  1.000E+00 
 o-g 01         asm all            400  2.000E-01  5.000E-01  1.000E+00  1.000E+00 
 o-g 03 sst     asm 181 0000       400  5.000E-02  4.000E-01  8.000E-01  8.000E-01 
 o-g 03         asm all            400  5.000E-02  4.000E-01  8.000E-01  8.000E-01 
 current fit of conventional ps data, ranges in mb
 o-g 01 ps      asm 120 0000       100  1.000E-01  1.000E+00  1.000E+00  1.000E+00 
 o-g 01         asm all            100  1.000E-01  1.000E+00  1.000E+00  1.000E+00 
"""


def test_dry_run(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv('CYLC_TASK_WORK_DIR', str(tmp_path))
    gsistat = tmp_path / 'gdas.t06z.gsistat'
    gsistat.write_text(GSISTAT)

    rows = db_gsi_obs_fit_totals.main(['20200101T06', '.env-example',
                                       '--gsistat', str(gsistat),
                                       '--dry-run'])

    printed = capsys.readouterr().out
    assert 'bias_fit_sst_data_all_GSIstage_1 None asm 0.2' in printed
    assert 'bias_fit_sst_data_all_GSIstage_3 None asm 0.05' in printed
    assert 'fit_psfc_data' not in printed
    assert {row.variable for row in rows} == {'fit_sst_data'}
    bias = next(row for row in rows if row.statistic == 'bias')
    assert db_gsi_obs_fit_totals.describe(bias)['measurement_units'] == 'K'
