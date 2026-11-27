#!/usr/bin/env python

"""Copyright 2026 NOAA
All rights reserved.

Store the GSI minimization diagnostics of one cycle (score-hv
gsi_minimization harvester) as score-db metrics, and report a GSI
minimization problem (step size "probable error" or penalty increase) as a
cylc WARNING message so the workflow can mail it::

    db_gsi_minimization.py $CYLC_TASK_CYCLE_POINT {{ ENV_PATH }}

The gsistat log is reused from a sibling task of the same cycle or
downloaded from S3, as in obs_usage_record.py. The metric types
gsi_<statistic>_outer_loop_<n> must be registered first
(put_gsi_minimization_metrics in db_test1.py).
"""

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import db_yaml_generator  # noqa: E402
from obs_usage_record import (download_gsistat, load_env, parse_cycle,  # noqa: E402
                              sibling_gsistat)

ALERTS = ('probable_error', 'penalty_increase')


def minimization_alerts(data):
    return [f'GSI minimization {row.statistic.replace("_", " ")} in outer loop '
            f'{row.outer_loop}' for row in data
            if row.statistic in ALERTS and row.value]


def cylc_warning(message):
    print(f'WARNING: {message}')
    if os.getenv('CYLC_TASK_JOB') and os.getenv('CYLC_WORKFLOW_ID'):
        subprocess.run(['cylc', 'message', '--', os.environ['CYLC_WORKFLOW_ID'],
                        os.environ['CYLC_TASK_JOB'], f'WARNING:{message}'],
                       check=False)


def main(cycle_point, env_file):
    from score_db import file_utils, score_db_base
    from score_hv.harvester_base import harvest

    load_env(env_file)
    cycle = parse_cycle(cycle_point)
    path = sibling_gsistat(cycle_point, cycle)
    download_dir = None
    if path is None:
        download_dir = tempfile.mkdtemp(
            prefix='gsi_minimization_', dir=os.getenv('CYLC_TASK_WORK_DIR') or os.getcwd())
    try:
        if path is None:
            path, _ = download_gsistat(cycle, download_dir)
        harvest_config = {'harvester_name': 'gsi_minimization', 'filename': str(path)}
        data = harvest(harvest_config)
        if not data:
            cylc_warning(f'no GSI minimization output found in {path.name}')
            return
        yaml_file = db_yaml_generator.generate_harvest_metrics_yaml(
            os.getenv('EXPERIMENT_NAME'), os.getenv('EXPERIMENT_WALLCLOCK_START'),
            'gsi_minimization', harvest_config)
        file_utils.is_valid_readable_file(yaml_file)
        response = score_db_base.handle_request(yaml_file)
        os.remove(yaml_file)
        if not response.success:
            print(response.message)
            print(response.errors)
            raise RuntimeError('score-db returned a failure message')
    finally:
        if download_dir:
            shutil.rmtree(download_dir, ignore_errors=True)
    for message in minimization_alerts(data):
        cylc_warning(f'{cycle:%Y%m%d%H}: {message}')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
