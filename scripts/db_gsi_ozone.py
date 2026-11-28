#!/usr/bin/env python

"""Store GSI ozone obs diagnostics by outer loop from the statsoz section of
the cycle's gsistat file (score-hv gsi_ozone harvester, score-db gsi_ozone
translator). jiter 1 is O-B and jiter miter+1 is O-A. Metric names:

    level:   <statistic>_ozone_<sensor>_GSIstage_<jiter>
             (level = GSI ozone level index, 0 for total column;
             usage = asm, or mon for monitored levels)
    summary: <statistic>_ozone_summary_<dtype>_<dplat>_GSIstage_<jiter>
    total:   <statistic>_ozone_total_GSIstage_<jiter>

usage: db_gsi_ozone.py CYCLE ENV_FILE [--gsistat PATH] [--dry-run]
"""

import gsistat_store

RECORDS = ['level', 'summary', 'total']

# None stores every ozone sensor in the gsistat file
SENSORS = None


def describe(row):
    return {
        'long_name': row.longname,
        'measurement_type': 'gsi_ozone',
        # ozone units depend on the sensor (e.g. DU for total column,
        # ppmv for profile levels)
        'measurement_units': None,
        'stat_type': row.statistic,
        'stage': str(row.iteration),
        'obs_platform': row.sensor,
        'description': {'harvester': 'gsi_ozone', 'record': row.record,
                        'sensor': row.sensor, 'outer_loop': row.iteration},
    }


def main(argv=None):
    return gsistat_store.main('gsi_ozone', 'gsi_ozone',
                              {'records': RECORDS, 'sensors': SENSORS},
                              describe, argv)


if __name__ == '__main__':
    main()
