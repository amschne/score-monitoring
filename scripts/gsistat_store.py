#!/usr/bin/env python

"""Shared steps for the db_gsi_*.py tasks that store metrics harvested from a
cycle's GSI gsistat file in score-db:

  1. get the gsistat file: from S3 (same environment variables as
     db_gsi_conv_all_obsfit.py), or from a local file with --gsistat
  2. harvest it locally with score-hv and translate it with the score-db
     translator to find the metric type names
  3. register the metric types that are not yet in score-db (skipped with
     --dry-run, which prints the metric names and values instead)
  4. submit the harvest request to score-db

usage: db_gsi_<name>.py CYCLE ENV_FILE [--gsistat PATH] [--dry-run]
    CYCLE is the cylc cycle point (%Y%m%dT%H) and ENV_FILE is relative to the
    repository root, as for the other db_*.py tasks.
"""

import argparse
import datetime as dt
import json
import os
import pathlib
import shutil
import tempfile

from dotenv import load_dotenv

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('cycle', help='cycle point, %%Y%%m%%dT%%H')
    parser.add_argument('env', help='environment file, relative to the '
                        'repository root')
    parser.add_argument('--gsistat', help='read this local gsistat file '
                        'instead of downloading it from S3')
    parser.add_argument('--dry-run', action='store_true',
                        help='harvest and translate only; print the metrics '
                        'without registering or storing anything')
    return parser.parse_args(argv)


def work_dir():
    return os.getenv('CYLC_TASK_WORK_DIR') or tempfile.mkdtemp()


def local_gsistat(path, cycle, member='control'):
    """copy a local file to the gsistats.YYYYMMDDHH_<member> name that the
    score-hv gsistat harvesters use to get the cycle time"""
    destination = os.path.join(work_dir(),
                               f'gsistats.{cycle:%Y%m%d%H}_{member}')
    if os.path.abspath(path) != os.path.abspath(destination):
        shutil.copyfile(path, destination)
    return destination


def download_gsistat(cycle, member='control'):
    """download the cycle's gsistat file from S3 (see the GSI_FIT_FILE_*
    and STORAGE_LOCATION_* environment variables in the README)"""
    import boto3
    from botocore import UNSIGNED
    from botocore.client import Config

    name_format = os.getenv('GSI_FIT_FILE_NAME_FORMAT')
    if not name_format:
        raise ValueError('Did not receive a GSI fit file format. Please '
                         'specify GSI_FIT_FILE_NAME_FORMAT in your '
                         'environment configuration file')
    signature = 's3v4' if os.getenv('AWS_ACCESS_KEY_ID') else UNSIGNED
    s3 = boto3.resource(
        's3',
        aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID'),
        aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY'),
        config=Config(signature_version=signature))
    bucket = s3.Bucket(os.getenv('STORAGE_LOCATION_BUCKET'))

    key = os.getenv('STORAGE_LOCATION_KEY')
    if os.getenv('GSI_FIT_FILE_KEY'):
        key = f"{key}/{os.getenv('GSI_FIT_FILE_KEY')}"
    prefix = cycle.strftime(key + '/')
    destination = os.path.join(work_dir(),
                               f'gsistats.{cycle:%Y%m%d%H}_{member}')
    bucket.download_file(prefix + cycle.strftime(name_format), destination)
    return destination


def metric_types(rows, translate, describe):
    """return {name: metric type body} for the translated rows; describe(row)
    returns the long_name, measurement_type, measurement_units, stat_type,
    stage, obs_platform and description (dict) of a harvested row"""
    bodies = dict()
    for row in rows:
        name = translate(row).name
        if name not in bodies:
            body = dict(describe(row))
            body['description'] = json.dumps(body.get('description', {}))
            bodies[name] = dict(body, name=name)
    return bodies


def register_missing(bodies, existing_names, handle_request):
    """register the metric types that are not in existing_names; return the
    names that were registered"""
    missing = sorted(set(bodies) - set(existing_names))
    for name in missing:
        response = handle_request({'db_request_name': 'metric_types',
                                   'method': 'PUT',
                                   'body': bodies[name]})
        if not response.success:
            raise RuntimeError(f'could not register metric type {name}: '
                               f'{response.message} {response.errors}')
    return missing


def main(harvester_name, translator_name, harvest_options, describe,
         argv=None):
    args = parse_args(argv)
    load_dotenv(REPO_ROOT / args.env)
    cycle = dt.datetime.strptime(args.cycle, '%Y%m%dT%H')

    from score_hv.harvester_base import harvest
    from score_db.hv_translator_registry import translator_registry

    if args.gsistat:
        filename = local_gsistat(args.gsistat, cycle)
    else:
        filename = download_gsistat(cycle)
    harvest_config = dict(harvest_options, harvester_name=harvester_name,
                          filename=filename)
    rows = harvest(harvest_config)
    translate = translator_registry[translator_name].translate
    bodies = metric_types(rows, translate, describe)
    print(f'{harvester_name}: {len(rows)} metrics, {len(bodies)} metric '
          f'types for {cycle:%Y-%m-%d %H}Z')

    if args.dry_run:
        for row in rows:
            metric = translate(row)
            print(metric.name, metric.level, metric.usage, metric.value)
        return rows

    from score_db import score_db_base
    from score_db.metric_types import get_all_metric_types
    import db_yaml_generator

    records = get_all_metric_types().details.get('records')
    existing = set() if records is None else set(records['name'])
    for name in register_missing(bodies, existing,
                                 score_db_base.handle_request):
        print(f'registered metric type {name}')

    yaml_file = db_yaml_generator.generate_harvest_metrics_yaml(
        os.getenv('EXPERIMENT_NAME'), os.getenv('EXPERIMENT_WALLCLOCK_START'),
        translator_name, harvest_config)
    response = score_db_base.handle_request(yaml_file)
    if not response.success:
        print(response.message)
        print(response.errors)
        raise RuntimeError('score-db returned a failure message')
    return rows
