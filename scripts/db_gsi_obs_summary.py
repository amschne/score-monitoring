#!/usr/bin/env python

"""Store per obs type counts, penalties and qc rejections by GSI outer loop
from the cycle's gsistat file (score-hv gsi_obs_summary harvester, score-db
gsi_obs_summary translator), as metrics named
<statistic>_obs_summary_<obs_type>_GSIstage_<jiter>, where jiter 1 is O-B and
jiter miter+1 is O-A. Statistics: nread, nkeep, nassim, penalty, qc_penalty,
penalty_per_ob, qc_penalty_per_ob, n_gross_fail, n_nonlinqc_fail and
n_statsqc_fail_{nh,sh,tr} (gps).

usage: db_gsi_obs_summary.py CYCLE ENV_FILE [--gsistat PATH] [--dry-run]
"""

import gsistat_store

# None stores every obs type in the gsistat file (e.g. psfc, tcp, uv, spd, t,
# q, pw, sst, gps_ref, gps_bnd)
OBS_TYPES = None


def describe(row):
    return {
        'long_name': row.longname,
        'measurement_type': 'gsi_obs_summary',
        'measurement_units': row.units,
        'stat_type': row.statistic,
        'stage': str(row.iteration),
        'obs_platform': row.obs_type,
        'description': {'harvester': 'gsi_obs_summary',
                        'obs_type': row.obs_type,
                        'outer_loop': row.iteration},
    }


def main(argv=None):
    return gsistat_store.main('gsi_obs_summary', 'gsi_obs_summary',
                              {'obs_types': OBS_TYPES}, describe, argv)


if __name__ == '__main__':
    main()
