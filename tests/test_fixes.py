"""Tests for the five fixes.  Run: python test_fixes.py"""
import datetime as dt
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
APP_DIR = HERE.parent if (HERE.parent / "celnav_scenarios.py").is_file() else HERE
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

import celnav_scenarios as scn
import celnav_service as sv

core = sv.core
UTC = dt.timezone.utc


def lops(azimuths, wrong=None, error=10.0, lat=41.0, lon=28.0, alt=40.0):
    out = []
    for i, z in enumerate(azimuths):
        dec = core.asn(core.sn(lat) * core.sn(alt) + core.cs(lat) * core.cs(alt) * core.cs(z))
        lha = core.atn2(-core.sn(z) * core.cs(alt),
                        core.sn(alt) * core.cs(lat) - core.cs(alt) * core.sn(lat) * core.cs(z))
        gha = core.m360(lha - lon)
        ho = core.sight_red(lat, lon, gha, dec)[0] + (error / 60.0 if i == wrong else 0.0)
        out.append(dict(gha=gha, dec=dec, ho=ho))
    return out


def outlier(sights):
    r = core.solve_fix_ls(41.0, 28.0, sights)
    return core.find_outlier(41.0, 28.0, sights, r['rms'])


class Fixes(unittest.TestCase):
    def test_scenarios_still_pass(self):
        bad = [s['id'] for s in scn.scenarios_for(None) if not scn.run_scenario(s)['ok']]
        self.assertEqual(bad, [])

    def test_artificial_horizon_high_sun(self):
        st = sv.merge_settings(dict(art_hor=1))
        date, hms = (21, 6, 2027), (8, 0, 0)
        jd = sv.clock_to_jd(date, hms, st)
        reading = sv.estimated_hs(st, 1, 0, jd, 1)
        self.assertTrue(90 < reading <= core.HS_MAX_ART, reading)
        spec = sv.sight_spec(1, 0, date, hms, sv.dms(reading))
        out = sv.run_mode('single', st, [spec])
        self.assertTrue(out['ok'], out['error'])
        self.assertLess(abs(out['result']['inter']), 0.1)

    def test_unreachable_reading_left_empty(self):
        st = sv.merge_settings(dict(art_hor=1, lat=23.4, lon=0.0))
        s = sv.sights_from_finder(dict(items=[dict(body=1, idx=0)]), (21, 6, 2027), (12, 0, 0), st)[0]
        self.assertEqual(s['readings'][0]['hs'], ("", "", ""))
        self.assertFalse(s['est'])

    def test_outlier_found(self):
        for az in ([15, 100, 170, 290], [15, 87, 159, 231, 303], [20, 80, 140, 200, 260, 320]):
            for wrong in range(len(az)):
                self.assertEqual(outlier(lops(az, wrong)), wrong, (az, wrong))

    def test_outlier_not_guessed(self):
        self.assertIsNone(outlier(lops([15, 135, 255], 0)))        # 3 LOPs
        self.assertIsNone(outlier(lops([15, 105, 195, 285], 0)))   # ambiguous
        self.assertIsNone(outlier(lops([15, 87, 159, 231, 303])))  # clean

    def test_watch_date_after_midnight(self):
        utc = dt.datetime(2027, 1, 1, 22, 30, tzinfo=UTC)
        self.assertEqual(sv.date_tuple(sv.watch_now(dict(zone=3), utc)), (2, 1, 2027))
        self.assertEqual(sv.date_tuple(sv.solar_now(28.0, utc)), (2, 1, 2027))
        self.assertEqual(sv.date_tuple(sv.solar_now(-150.0, utc)), (1, 1, 2027))


if __name__ == "__main__":
    unittest.main()
