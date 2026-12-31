"""Exact-day CP3 schedule, anchored to the approved final CP2 cutoff."""
from datetime import date, timedelta
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
RUN_NAME='cp3_34_30_90_v2'
RUN_DIR=ROOT/'spark_output'/RUN_NAME
FIGURE_SUBDIR='nbt_cp3_34_30_90'
SOURCE_START=date(2018,9,20)
FINAL_CUTOFF=date(2020,7,28)
COMPARISONS=(('days_30',30),('days_90',90))
AUDIT_CUTOFFS=['2019-12-31','2020-04-29','2020-07-28']
INJECTION_CUTOFF='2020-04-29'
INJECTION_DATE='2020-04-30'


def make_schedule(source_start=SOURCE_START,final_cutoff=FINAL_CUTOFF):
    first_full=source_start+timedelta(days=364)
    days=[]
    current=final_cutoff
    while current>=first_full:
        days.append(current)
        current-=timedelta(days=30)
    days.sort()
    baselines=[d for d in days if d+timedelta(days=90)<=final_cutoff]
    if not baselines:
        raise ValueError('Need 365 days of history plus 90 days of follow-up')
    return [d.isoformat() for d in days],[d.isoformat() for d in baselines]


CUTOFFS,BASELINES=make_schedule()
