"""Guard against month-end horizons, leaked dates and incomplete history."""
import sys
import unittest
from datetime import date,timedelta
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from duy_nbt_cp3_config import make_schedule,SOURCE_START,FINAL_CUTOFF


class TestExactDaySchedule(unittest.TestCase):
    def test_same_baselines_and_exact_followup(self):
        dates,baselines=make_schedule()
        self.assertEqual((len(dates),len(baselines)),(11,8))
        self.assertEqual((dates[0],dates[-1]),('2019-10-02','2020-07-28'))
        self.assertEqual(baselines[-1],'2020-04-29')
        self.assertIn('2020-02-29',dates)
        parsed=[date.fromisoformat(d) for d in dates]
        self.assertTrue(all((b-a).days==30 for a,b in zip(parsed,parsed[1:])))
        for baseline in baselines:
            start=date.fromisoformat(baseline)
            self.assertGreaterEqual((start-SOURCE_START).days+1,365)
            for horizon in (30,90):
                end=start+timedelta(days=horizon)
                self.assertIn(end.isoformat(),dates)
                self.assertLessEqual(end,FINAL_CUTOFF)

    def test_minimum_complete_history_inclusive_boundary(self):
        start=date(2018,9,20)
        end=start+timedelta(days=364+90)
        dates,baselines=make_schedule(start,end)
        self.assertEqual(baselines,[(start+timedelta(days=364)).isoformat()])
        with self.assertRaises(ValueError):make_schedule(start,end-timedelta(days=1))


if __name__=='__main__':unittest.main()
