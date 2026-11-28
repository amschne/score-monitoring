#!/usr/bin/env python

"""Store total-column obs fit statistics (count, bias, rms, cpen, qcpen) by
GSI outer loop and usage (asm/rej/mon) from the o-g tables of the cycle's
gsistat file (score-hv gsi_obs_fit_totals harvester, score-db
gsi_conventional_obs translator), as metrics named
<statistic>_<variable>_<type>_GSIstage_<jiter>. jiter 1 is O-B and jiter
miter+1 is O-A, so comparing the stages shows how much the analysis drew to
the obs.

The defaults cover obs that the gsi_obsfit task (psfc, uv, t, q) does not, so
the two tasks never store the same metric name.

usage: db_gsi_obs_fit_totals.py CYCLE ENV_FILE [--gsistat PATH] [--dry-run]
"""

import gsistat_store

VARIABLES = ['fit_pw_data', 'fit_sst_data', 'fit_tcp_data', 'fit_gps_data',
             'fit_spd_data']

# 'all' (every obs type) or prepbufr obs types, e.g. '153' (GPS pw)
TYPES = ['all']


def describe(row):
    return {
        'long_name': f'{row.longname} ({row.statistic})',
        'measurement_type': 'gsi_obs_fit',
        'measurement_units': row.units,
        'stat_type': row.statistic,
        'stage': str(row.iteration),
        'obs_platform': row.type,
        'description': {'harvester': 'gsi_obs_fit_totals',
                        'variable': row.variable, 'obs_type': row.type,
                        'outer_loop': row.iteration,
                        'layer_hPa': [row.plevs_top[0], row.plevs_bot[0]]},
    }


def main(argv=None):
    return gsistat_store.main(
        'gsi_obs_fit_totals', 'gsi_conventional_obs',
        {'variables': VARIABLES, 'types': TYPES}, describe, argv)


if __name__ == '__main__':
    main()
