"""Guided test scenarios for CELNAV PRO (V3.3 handbook data) and their runner.

Every scenario is plain data (settings, sights, expected values with
tolerances).  `run_scenario` executes it through the same service layer that the
GUI forms use and returns one row per check, so the same scenarios drive the
Test Center on the phone and the automated tests in tests/."""
import math
import os
import tempfile

import celnav_service as sv

core = sv.core

SUN, MOON, POLARIS, STAR, PLANET = 1, 2, 3, 4, 5
VENUS, MARS, JUPITER, SATURN = 0, 1, 2, 3

SCENARIOS = [{'id': 'M1-1',
  'menu': 1,
  'title': 'Sun · 20°N 150°W',
  'mode': 'single',
  'settings': {'lat': 20.0, 'lon': -150.0},
  'sights': [{'body': SUN,
              'idx': 0,
              'date': (1, 1, 2027),
              'readings': [{'t': (18, 0, 0), 'hs': (16, 28, 51.5)}],
              'limb': 1}],
  'params': {},
  'info': 'Ho ≈ Hc expected: intercept ~0 NM, single LOP.',
  'checks': [{'key': 'abs_inter', 'expected': 0.0, 'tol': 0.15, 'label': 'Intercept', 'unit': 'NM'},
             {'key': 'zn', 'expected': 123, 'tol': 1.0, 'label': 'Azimuth Zn', 'unit': '°'}],
  'kind': 'test',
  'link': False},
 {'id': 'M1-2',
  'menu': 1,
  'title': 'Moon · 20°N 150°W',
  'mode': 'single',
  'settings': {'lat': 20.0, 'lon': -150.0},
  'sights': [{'body': MOON,
              'idx': 0,
              'date': (1, 1, 2027),
              'readings': [{'t': (18, 0, 0), 'hs': (50, 6, 36.5)}],
              'limb': 1}],
  'params': {},
  'info': 'Ho ≈ Hc expected: intercept ~0 NM, single LOP.',
  'checks': [{'key': 'abs_inter', 'expected': 0.0, 'tol': 0.15, 'label': 'Intercept', 'unit': 'NM'},
             {'key': 'zn', 'expected': 197, 'tol': 1.0, 'label': 'Azimuth Zn', 'unit': '°'}],
  'kind': 'test',
  'link': False},
 {'id': 'M1-3',
  'menu': 1,
  'title': 'Polaris · 41°N 28°E',
  'mode': 'single',
  'settings': {'lat': 41.0, 'lon': 28.0},
  'sights': [{'body': POLARIS,
              'idx': 0,
              'date': (15, 1, 2027),
              'readings': [{'t': (20, 0, 0), 'hs': (41, 30, 58.2)}],
              'limb': 3}],
  'params': {},
  'info': 'Ho ≈ Hc expected: intercept ~0 NM, single LOP.',
  'checks': [{'key': 'abs_inter', 'expected': 0.0, 'tol': 0.15, 'label': 'Intercept', 'unit': 'NM'},
             {'key': 'zn', 'expected': 360, 'tol': 1.0, 'label': 'Azimuth Zn', 'unit': '°'}],
  'kind': 'test',
  'link': False},
 {'id': 'M1-4',
  'menu': 1,
  'title': 'Sirius · 20°N 150°W',
  'mode': 'single',
  'settings': {'lat': 20.0, 'lon': -150.0},
  'sights': [{'body': STAR,
              'idx': 4,
              'date': (15, 1, 2027),
              'readings': [{'t': (5, 0, 0), 'hs': (18, 48, 12.7)}],
              'limb': 3}],
  'params': {},
  'info': 'Ho ≈ Hc expected: intercept ~0 NM, single LOP.',
  'checks': [{'key': 'abs_inter', 'expected': 0.0, 'tol': 0.15, 'label': 'Intercept', 'unit': 'NM'},
             {'key': 'zn', 'expected': 117, 'tol': 1.0, 'label': 'Azimuth Zn', 'unit': '°'}],
  'kind': 'test',
  'link': False},
 {'id': 'M1-5',
  'menu': 1,
  'title': 'Venus · 41°N 28°E',
  'mode': 'single',
  'settings': {'lat': 41.0, 'lon': 28.0},
  'sights': [{'body': PLANET,
              'idx': VENUS,
              'date': (15, 1, 2027),
              'readings': [{'t': (5, 0, 0), 'hs': (24, 26, 14.4)}],
              'limb': 3}],
  'params': {},
  'info': 'Ho ≈ Hc expected: intercept ~0 NM, single LOP.',
  'checks': [{'key': 'abs_inter', 'expected': 0.0, 'tol': 0.15, 'label': 'Intercept', 'unit': 'NM'},
             {'key': 'zn', 'expected': 149, 'tol': 1.0, 'label': 'Azimuth Zn', 'unit': '°'}],
  'kind': 'test',
  'link': False},
 {'id': 'M1-6',
  'menu': 1,
  'title': 'Saturn · 41°N 28°E',
  'mode': 'single',
  'settings': {'lat': 41.0, 'lon': 28.0},
  'sights': [{'body': PLANET,
              'idx': SATURN,
              'date': (15, 1, 2027),
              'readings': [{'t': (18, 0, 0), 'hs': (34, 11, 5.7)}],
              'limb': 3}],
  'params': {},
  'info': 'Ho ≈ Hc expected: intercept ~0 NM, single LOP.',
  'checks': [{'key': 'abs_inter', 'expected': 0.0, 'tol': 0.15, 'label': 'Intercept', 'unit': 'NM'},
             {'key': 'zn', 'expected': 237, 'tol': 1.0, 'label': 'Azimuth Zn', 'unit': '°'}],
  'kind': 'test',
  'link': False},
 {'id': 'M2-A',
  'menu': 2,
  'title': 'A · Sun + Moon (daylight)',
  'mode': 'fix2',
  'settings': {'lat': 20.0, 'lon': -150.0},
  'sights': [{'body': SUN,
              'idx': 0,
              'date': (1, 1, 2027),
              'readings': [{'t': (18, 0, 0), 'hs': (16, 28, 51.5)}],
              'limb': 1},
             {'body': MOON,
              'idx': 0,
              'date': (1, 1, 2027),
              'readings': [{'t': (21, 0, 0), 'hs': (22, 46, 24.7)}],
              'limb': 1}],
  'params': {'sog': 8, 'cog': 90},
  'info': "8 kn / 090°, 3 h; fix should be near second DR.",
  'checks': [{'key': 'pos',
              'expected': (20.0, -149.57433),
              'tol': 0.3,
              'label': "Fix (near 2nd DR)",
              'unit': 'NM'},
             {'key': 'cut', 'expected': 115, 'tol': 2.0, 'label': 'Cut angle', 'unit': '°'}],
  'kind': 'test',
  'link': False},
 {'id': 'M2-B',
  'menu': 2,
  'title': 'B · Moon + Sirius (Night)',
  'mode': 'fix2',
  'settings': {'lat': 20.0, 'lon': -150.0},
  'sights': [{'body': MOON,
              'idx': 0,
              'date': (15, 1, 2027),
              'readings': [{'t': (5, 0, 0), 'hs': (63, 2, 43.0)}],
              'limb': 1},
             {'body': STAR,
              'idx': 4,
              'date': (15, 1, 2027),
              'readings': [{'t': (8, 0, 0), 'hs': (49, 47, 56.8)}],
              'limb': 3}],
  'params': {'sog': 8, 'cog': 90},
  'info': '8 kn / 090°, 3 saat.',
  'checks': [{'key': 'pos',
              'expected': (20.0, -149.57433),
              'tol': 0.3,
              'label': "Fix (near 2nd DR)",
              'unit': 'NM'},
             {'key': 'cut', 'expected': 99, 'tol': 2.0, 'label': 'Cut angle', 'unit': '°'}],
  'kind': 'test',
  'link': False},
 {'id': 'M2-C',
  'menu': 2,
  'title': 'C · Sirius + Aldebaran (stars)',
  'mode': 'fix2',
  'settings': {'lat': 20.0, 'lon': -150.0},
  'sights': [{'body': STAR,
              'idx': 4,
              'date': (1, 1, 2027),
              'readings': [{'t': (9, 0, 0), 'hs': (50, 7, 6.5)}],
              'limb': 3},
             {'body': STAR,
              'idx': 1,
              'date': (1, 1, 2027),
              'readings': [{'t': (12, 0, 0), 'hs': (31, 24, 45.5)}],
              'limb': 3}],
  'params': {'sog': 8, 'cog': 90},
  'info': '8 kn / 090°, 3 saat.',
  'checks': [{'key': 'pos',
              'expected': (20.0, -149.57433),
              'tol': 0.3,
              'label': "Fix (near 2nd DR)",
              'unit': 'NM'},
             {'key': 'cut', 'expected': 121, 'tol': 2.0, 'label': 'Cut angle', 'unit': '°'}],
  'kind': 'test',
  'link': False},
 {'id': 'M2-D',
  'menu': 2,
  'title': 'D · Sun + Sun, 12 kn / 075°',
  'mode': 'fix2',
  'settings': {'lat': 41.0, 'lon': 28.0},
  'sights': [{'body': SUN,
              'idx': 0,
              'date': (21, 6, 2027),
              'readings': [{'t': (7, 0, 0), 'hs': (46, 35, 4.2)}],
              'limb': 1},
             {'body': SUN,
              'idx': 0,
              'date': (21, 6, 2027),
              'readings': [{'t': (10, 0, 0), 'hs': (71, 58, 7.4)}],
              'limb': 1}],
  'params': {'sog': 12, 'cog': 75},
  'info': '36 NM run; second DR ≈ 41°09.3′N 28°46.1′E.',
  'checks': [{'key': 'pos',
              'expected': (41.15529, 28.76882),
              'tol': 0.3,
              'label': "Fix (near 2nd DR)",
              'unit': 'NM'},
             {'key': 'cut', 'expected': 75, 'tol': 2.0, 'label': 'Cut angle', 'unit': '°'}],
  'kind': 'test',
  'link': False},
 {'id': 'M2-E',
  'menu': 2,
  'title': 'E · Venus + Vega (planet + star)',
  'mode': 'fix2',
  'settings': {'lat': 41.0, 'lon': 28.0},
  'sights': [{'body': PLANET,
              'idx': VENUS,
              'date': (15, 1, 2027),
              'readings': [{'t': (5, 0, 0), 'hs': (24, 26, 14.4)}],
              'limb': 3},
             {'body': STAR,
              'idx': 7,
              'date': (15, 1, 2027),
              'readings': [{'t': (5, 0, 0), 'hs': (43, 24, 33.1)}],
              'limb': 3}],
  'params': {},
  'info': 'Stationary vessel, simultaneous sights; no speed prompt.',
  'checks': [{'key': 'pos',
              'expected': (41.0, 28.0),
              'tol': 0.3,
              'label': "Fix (near 2nd DR)",
              'unit': 'NM'},
             {'key': 'cut', 'expected': 78, 'tol': 2.0, 'label': 'Cut angle', 'unit': '°'}],
  'kind': 'test',
  'link': False},
 {'id': 'M3-A',
  'menu': 3,
  'title': 'A · Sun meridian, stationary vessel',
  'mode': 'meridian',
  'settings': {'lat': 41.0, 'lon': 28.0},
  'sights': [{'body': SUN,
              'idx': 0,
              'date': (21, 12, 2027),
              'readings': [{'t': (10, 5, 53.3), 'hs': (25, 19, 29.5)}],
              'limb': 1}],
  'params': {'bearing': 1, 'sog': 0},
  'info': 'Sun transits due south: lat ≈ 41°N, lon ≈ 28°E.',
  'checks': [{'key': 'lat', 'expected': 41.0, 'tol': 0.6, 'label': 'Latitude', 'unit': '′'},
             {'key': 'lon', 'expected': 28.0, 'tol': 1.5, 'label': 'Longitude (LAN)', 'unit': '′'}],
  'kind': 'test',
  'link': False},
 {'id': 'M3-B',
  'menu': 3,
  'title': 'B · Underway (15 kn south)',
  'mode': 'meridian',
  'settings': {'lat': 41.0, 'lon': 28.0},
  'sights': [{'body': SUN,
              'idx': 0,
              'date': (21, 12, 2027),
              'readings': [{'t': (10, 10, 49.0), 'hs': (25, 44, 2.6)}],
              'limb': 1}],
  'params': {'bearing': 1, 'sog': 15, 'cog': 180},
  'info': 'Peak altitude occurs ~5 min after transit; correction recovers latitude and longitude.',
  'checks': [{'key': 'lat',
              'expected': 40.6004,
              'tol': 0.6,
              'label': 'Latitude (true 40°36.0′N)',
              'unit': '′'},
             {'key': 'lon', 'expected': 28.0, 'tol': 2.0, 'label': 'Longitude', 'unit': '′'},
             {'key': 'shift', 'expected': 5.0, 'tol': 0.6, 'label': 'Max altitude shift', 'unit': 'min'},
             {'key': 'corr', 'expected': -0.62, 'tol': 0.1, 'label': 'Altitude correction', 'unit': '′'}],
  'kind': 'test',
  'link': False},
 {'id': 'M3-C',
  'menu': 3,
  'title': 'C · Same sight with speed 0 (comparison)',
  'mode': 'meridian',
  'settings': {'lat': 41.0, 'lon': 28.0},
  'sights': [{'body': SUN,
              'idx': 0,
              'date': (21, 12, 2027),
              'readings': [{'t': (10, 10, 49.0), 'hs': (25, 44, 2.6)}],
              'limb': 1}],
  'params': {'bearing': 1, 'sog': 0},
  'kind': 'demo',
  'info': 'Without correction, longitude is off by ~74′: shows error magnitude.',
  'checks': [{'key': 'lat', 'expected': 40.59, 'tol': 0.6, 'label': 'Latitude', 'unit': '′'},
             {'key': 'lon', 'expected': 26.768, 'tol': 1.5, 'label': 'Longitude (erroneous)', 'unit': '′'}],
  'link': False},
 {'id': 'M4-A',
  'menu': 4,
  'title': 'A · Polaris, 41°N',
  'mode': 'polar',
  'settings': {'lat': 41.0, 'lon': 28.0},
  'sights': [{'body': POLARIS,
              'idx': 0,
              'date': (15, 1, 2027),
              'readings': [{'t': (20, 0, 0), 'hs': (41, 30, 58.2)}],
              'limb': 3}],
  'params': {},
  'info': 'North latitude: Polaris selected automatically.',
  'checks': [{'key': 'lat', 'expected': 41.0, 'tol': 0.3, 'label': 'Latitude', 'unit': '′'}],
  'kind': 'test',
  'link': False},
 {'id': 'M4-B',
  'menu': 4,
  'title': 'B · Sigma Octantis, 41°S (night 18:00 UTC)',
  'mode': 'polar',
  'settings': {'lat': -41.0, 'lon': 28.0},
  'sights': [{'body': STAR,
              'idx': -1,
              'date': (15, 4, 2027),
              'readings': [{'t': (18, 0, 0), 'hs': (39, 51, 16.7)}],
              'limb': 3}],
  'params': {},
  'info': 'South latitude: Sigma Octantis selected, faint-star warning expected.',
  'checks': [{'key': 'lat', 'expected': -41.0, 'tol': 0.3, 'label': 'Latitude', 'unit': '′'},
             {'key': 'warn', 'expected': 'faint', 'tol': 0, 'label': 'Faint-star warning', 'unit': ''}],
  'kind': 'test',
  'link': False},
 {'id': 'M5-A',
  'menu': 5,
  'title': 'A · Auto LAN, 41°N 28°E, 21 Dec 2027',
  'mode': 'lan',
  'settings': {'lat': 41.0, 'lon': 28.0},
  'sights': [],
  'params': {'date': (21, 12, 2027)},
  'info': 'LAN ≈ 10:05:53 UTC; Dec ≈ 23°26′G; Hc ≈ 25°34′.',
  'checks': [{'key': 'lan_sec', 'expected': 36353, 'tol': 4, 'label': 'LAN (UTC)', 'unit': 's'},
             {'key': 'dec', 'expected': -23.435, 'tol': 0.02, 'label': 'Sun Dec', 'unit': '°'},
             {'key': 'hc', 'expected': 25.565, 'tol': 0.03, 'label': 'Expected Hc', 'unit': '°'},
             {'key': 'zn', 'expected': 180.0, 'tol': 0.5, 'label': 'Zn', 'unit': '°'}],
  'kind': 'test',
  'link': False},
 {'id': 'M6-A',
  'menu': 6,
  'title': 'A · Four bodies, underway (incl. Saturn)',
  'mode': 'multi',
  'settings': {'lat': 20.0, 'lon': -150.0},
  'sights': [{'body': STAR,
              'idx': 4,
              'date': (15, 1, 2027),
              'readings': [{'t': (5, 0, 0), 'hs': (18, 48, 12.7)}],
              'limb': 3},
             {'body': PLANET,
              'idx': SATURN,
              'date': (15, 1, 2027),
              'readings': [{'t': (5, 6, 0), 'hs': (53, 51, 28.9)}],
              'limb': 3},
             {'body': STAR,
              'idx': 9,
              'date': (15, 1, 2027),
              'readings': [{'t': (5, 12, 0), 'hs': (11, 31, 33.5)}],
              'limb': 3},
             {'body': STAR,
              'idx': 1,
              'date': (15, 1, 2027),
              'readings': [{'t': (5, 18, 0), 'hs': (65, 40, 44.8)}],
              'limb': 3}],
  'params': {'sog': 10, 'cog': 60},
  'info': '10 kn / 060°. Fix should plot on true position, RMS ≈ 0.',
  'checks': [{'key': 'pos',
              'expected': (20.025, -149.95392),
              'tol': 0.3,
              'label': 'Fix (true position)',
              'unit': 'NM'},
             {'key': 'rms', 'expected': 0.0, 'tol': 0.3, 'label': 'RMS', 'unit': 'NM'}],
  'kind': 'test',
  'link': False},
 {'id': 'M6-B',
  'menu': 6,
  'title': 'B · Star Finder triple: Betelgeuse + Polaris + Saturn',
  'mode': 'multi',
  'settings': {'lat': 41.0, 'lon': 28.0},
  'sights': [{'body': STAR,
              'idx': 3,
              'date': (15, 1, 2027),
              'readings': [{'t': (18, 0, 0), 'hs': (43, 31, 48.2)}],
              'limb': 3},
             {'body': POLARIS,
              'idx': 0,
              'date': (15, 1, 2027),
              'readings': [{'t': (18, 2, 0), 'hs': (41, 37, 51.6)}],
              'limb': 3},
             {'body': PLANET,
              'idx': SATURN,
              'date': (15, 1, 2027),
              'readings': [{'t': (18, 4, 0), 'hs': (33, 33, 2.7)}],
              'limb': 3}],
  'params': {'sog': 0},
  'info': 'Stationary vessel; three LOPs intersect at one point.',
  'checks': [{'key': 'pos', 'expected': (41.0, 28.0), 'tol': 0.25, 'label': 'Fix', 'unit': 'NM'},
             {'key': 'rms', 'expected': 0.0, 'tol': 0.25, 'label': 'RMS', 'unit': 'NM'}],
  'kind': 'test',
  'link': False},
 {'id': 'M6-C',
  'menu': 6,
  'title': 'C · +3′ error on Saturn sight',
  'mode': 'multi',
  'settings': {'lat': 41.0, 'lon': 28.0},
  'sights': [{'body': STAR,
              'idx': 3,
              'date': (15, 1, 2027),
              'readings': [{'t': (18, 0, 0), 'hs': (43, 31, 48.2)}],
              'limb': 3},
             {'body': POLARIS,
              'idx': 0,
              'date': (15, 1, 2027),
              'readings': [{'t': (18, 2, 0), 'hs': (41, 37, 51.6)}],
              'limb': 3},
             {'body': PLANET,
              'idx': SATURN,
              'date': (15, 1, 2027),
              'readings': [{'t': (18, 4, 0), 'hs': (33, 36, 2.7)}],
              'limb': 3}],
  'params': {'sog': 0},
  'kind': 'demo',
  'info': "Bad sight stands out in intercept column: Saturn 3.0 NM, others ≈ 0. RMS ≈ 1.6 NM; warning expected.",
  'checks': [{'key': 'rms', 'expected': 1.62, 'tol': 0.2, 'label': 'RMS', 'unit': 'NM'},
             {'key': 'lop_inter',
              'expected': 3.0,
              'tol': 0.3,
              'label': 'Saturn intercept',
              'unit': 'NM',
              'name': 'Saturn'},
             {'key': 'lop_inter',
              'expected': 0.0,
              'tol': 0.3,
              'label': 'Betelgeuse intercept',
              'unit': 'NM',
              'name': 'Betelgeuse'},
             {'key': 'warn', 'expected': 'scatter', 'tol': 0, 'label': 'Spread warning', 'unit': ''}],
  'link': False},
 {'id': 'M7-A',
  'menu': 7,
  'title': 'A · North night, 41°N 28°E, 15 Jan 2027 18:00',
  'mode': 'finder',
  'settings': {'lat': 41.0, 'lon': 28.0},
  'params': {'date': (15, 1, 2027), 'hms': (18, 0, 0)},
  'info': '8 bodies; 6 two-LOP, 5 three-LOP options; top triple Q ≈ 99%.',
  'checks': [{'key': 'sun_alt', 'expected': -32.7, 'tol': 0.3, 'label': 'Sun altitude', 'unit': '°'},
             {'key': 'n_rows', 'expected': 8, 'tol': 0, 'label': 'Visible body', 'unit': ''},
             {'key': 'pair_names',
              'expected': ['Aldebaran', 'Moon'],
              'tol': 0,
              'label': '1st two-LOP pair',
              'unit': '',
              'index': 0},
             {'key': 'triple_names',
              'expected': ['Betelgeuse', 'Polaris', 'Saturn'],
              'tol': 0,
              'label': '1st triple',
              'unit': '',
              'index': 0},
             {'key': 'triple_q',
              'expected': 0.99,
              'tol': 0.02,
              'label': '1st triple Q',
              'unit': '',
              'index': 0}],
  'sights': [],
  'kind': 'test',
  'link': False},
 {'id': 'M7-B',
  'menu': 7,
  'title': 'B · North daylight, 3 Jan 2027 09:00',
  'mode': 'finder',
  'settings': {'lat': 41.0, 'lon': 28.0},
  'params': {'date': (3, 1, 2027), 'hms': (9, 0, 0)},
  'info': 'Daylight list Sun/Moon/Venus; no triple.',
  'checks': [{'key': 'sky', 'expected': 'day', 'tol': 0, 'label': 'Sky', 'unit': ''},
             {'key': 'pair_names',
              'expected': ['Moon', 'Sun'],
              'tol': 0,
              'label': '1st pair',
              'unit': '',
              'index': 0},
             {'key': 'n_triples', 'expected': 0, 'tol': 0, 'label': 'Triple count', 'unit': ''}],
  'sights': [],
  'kind': 'test',
  'link': False},
 {'id': 'M7-C',
  'menu': 7,
  'title': 'C · South night, 33°51.6′S 151°12.6′E, 21 Dec 2027 17:00',
  'mode': 'finder',
  'settings': {'lat': -33.86, 'lon': 151.21},
  'params': {'date': (21, 12, 2027), 'hms': (17, 0, 0)},
  'info': 'Densest list: many bodies and triples.',
  'checks': [{'key': 'sun_alt', 'expected': -17.5, 'tol': 0.3, 'label': 'Sun altitude', 'unit': '°'},
             {'key': 'pair_names',
              'expected': ['Jupiter', 'Rigil Kentaurus'],
              'tol': 0,
              'label': '1st pair',
              'unit': '',
              'index': 0},
             {'key': 'triple_names',
              'expected': ['Gacrux', 'Moon', 'Regulus'],
              'tol': 0,
              'label': '1st triple',
              'unit': '',
              'index': 0}],
  'sights': [],
  'kind': 'test',
  'link': False},
 {'id': 'M7-D',
  'menu': 7,
  'title': 'D · Finder 1st pair → Menu 2 (Aldebaran + Moon)',
  'mode': 'link2',
  'settings': {'lat': 41.0, 'lon': 28.0},
  'params': {'date': (15, 1, 2027), 'hms': (18, 0, 0), 'option': 0},
  'sights': [{'body': STAR,
              'idx': 1,
              'date': (15, 1, 2027),
              'readings': [{'t': (18, 0, 0), 'hs': (61, 45, 53.7)}],
              'limb': 3},
             {'body': MOON,
              'idx': 0,
              'date': (15, 1, 2027),
              'readings': [{'t': (18, 0, 0), 'hs': (49, 49, 52.5)}],
              'limb': 1}],
  'link': True,
  'info': "Selected pair sent to Menu 2; entering Hs should fix at 41°N 28°E.",
  'checks': [{'key': 'pos', 'expected': (41.0, 28.0), 'tol': 0.3, 'label': 'Fix', 'unit': 'NM'},
             {'key': 'link_names',
              'expected': ['Aldebaran', 'Moon'],
              'tol': 0,
              'label': 'Transferred bodies',
              'unit': ''}],
  'kind': 'test'},
 {'id': 'M7-E',
  'menu': 7,
  'title': 'E · Finder 1st triple → Menu 6 (Betelgeuse + Polaris + Saturn)',
  'mode': 'link6',
  'settings': {'lat': 41.0, 'lon': 28.0},
  'params': {'date': (15, 1, 2027), 'hms': (18, 0, 0), 'option': 0},
  'sights': [{'body': STAR,
              'idx': 3,
              'date': (15, 1, 2027),
              'readings': [{'t': (18, 0, 0), 'hs': (43, 31, 48.2)}],
              'limb': 3},
             {'body': POLARIS,
              'idx': 0,
              'date': (15, 1, 2027),
              'readings': [{'t': (18, 0, 0), 'hs': (41, 37, 53.7)}],
              'limb': 3},
             {'body': PLANET,
              'idx': SATURN,
              'date': (15, 1, 2027),
              'readings': [{'t': (18, 0, 0), 'hs': (34, 11, 5.7)}],
              'limb': 3}],
  'link': True,
  'info': "Selected triple sent to Menu 6; entering Hs should fix at 41°N 28°E.",
  'checks': [{'key': 'pos', 'expected': (41.0, 28.0), 'tol': 0.3, 'label': 'Fix', 'unit': 'NM'},
             {'key': 'link_names',
              'expected': ['Betelgeuse', 'Polaris', 'Saturn'],
              'tol': 0,
              'label': 'Transferred bodies',
              'unit': ''}],
  'kind': 'test'},
 {'id': 'M8-A',
  'menu': 8,
  'title': 'A · Save / load DR',
  'mode': 'settings_dr',
  'settings': {'lat': 20.0, 'lon': -150.0},
  'params': {},
  'info': '20°N 150°W should stay unchanged on reload; signs verified.',
  'checks': [{'key': 'lat', 'expected': 20.0, 'tol': 0.01, 'label': 'Latitude', 'unit': '′'},
             {'key': 'lon', 'expected': -150.0, 'tol': 0.01, 'label': 'Longitude', 'unit': '′'}],
  'sights': [],
  'kind': 'test',
  'link': False},
 {'id': 'M8-B',
  'menu': 8,
  'title': 'B · Corrections (IE +1.0′, eye 2 m, 1008 mb, 15 °C)',
  'mode': 'settings_corr',
  'settings': {'lat': 20.0, 'lon': -150.0, 'ie': 1.0, 'eye': 2.0, 'pres': 1008.0, 'temp': 15.0},
  'params': {},
  'info': "IE +1′ adds 1′ to Ho; eye height 2 m dip adds ≈ −2.5′.",
  'checks': [{'key': 'ie_effect', 'expected': 1.0, 'tol': 0.05, 'label': 'IE effect', 'unit': '′'},
             {'key': 'dip', 'expected': -2.5, 'tol': 0.1, 'label': 'Dip correction', 'unit': '′'}],
  'sights': [],
  'kind': 'test',
  'link': False},
 {'id': 'M8-C',
  'menu': 8,
  'title': 'C · Time settings (Zone +3, watch error +5 s)',
  'mode': 'settings_time',
  'settings': {'lat': 41.0, 'lon': 28.0, 'zone': 3.0, 'werr': 5.0},
  'params': {'date': (1, 1, 2027), 'hms': (13, 0, 5)},
  'info': '13:00:05 local time → UTC 10:00:00.',
  'checks': [{'key': 'utc_sec', 'expected': 36000, 'tol': 0.05, 'label': 'UTC', 'unit': 's'}],
  'sights': [],
  'kind': 'test',
  'link': False},
 {'id': 'M8-D',
  'menu': 8,
  'title': 'D · Artificial horizon (Hs 60°02′, IE −2′, eye 10 m)',
  'mode': 'settings_arthor',
  'settings': {'lat': 41.0, 'lon': 28.0, 'ie': -2.0, 'eye': 10.0, 'art_hor': 1},
  'params': {},
  'info': 'Artificial horizon computes Ha = (Hs + IE) / 2 = 30°00′ and sets dip = 0.',
  'checks': [{'key': 'ha_deg', 'expected': 30.0, 'tol': 0.001, 'label': 'Apparent altitude Ha', 'unit': '°'},
             {'key': 'dip', 'expected': 0.0, 'tol': 0.001, 'label': 'Dip correction', 'unit': '′'}],
  'sights': [],
  'kind': 'test',
  'link': False},
 {'id': 'M8-E',
  'menu': 8,
  'title': 'E · Solar diameter IE (Off 33.5′, On 31.5′ → IE +1.0′)',
  'mode': 'settings_solar_ie',
  'settings': {},
  'params': {'off_arc': 33.5, 'on_arc': 31.5, 'date': (21, 6, 2027)},
  'info': 'IE = (33.5 − 31.5)/2 = +1.0′; measured Sun SD = 16.25′.',
  'checks': [{'key': 'ie', 'expected': 1.0, 'tol': 0.01, 'label': 'Computed IE', 'unit': '′'},
             {'key': 'sd_obs', 'expected': 16.25, 'tol': 0.01, 'label': 'Measured Sun SD', 'unit': '′'}],
  'sights': [],
  'kind': 'test',
  'link': False},
 {'id': 'M9-A',
  'menu': 9,
  'title': 'Self-test (automated numerical check)',
  'mode': 'selftest',
  'settings': {},
  'params': {},
  'sights': [],
  'info': 'Calendar, Sun/Moon/Venus/Jupiter/Sirius ephemeris, reduction, and fix solver.',
  'checks': [{'key': 'text', 'expected': 'ALL PASS', 'tol': 0, 'label': 'Result', 'unit': ''}],
  'kind': 'test',
  'link': False}]

MENU_TITLES = {1: "Menu 1 · Single Sight", 2: "Menu 2 · Two-Sight Fix", 3: "Menu 3 · Meridian Latitude",
               4: "Menu 4 · Pole Star", 5: "Menu 5 · Auto LAN", 6: "Menu 6 · Multi-Sight Fix",
               7: "Menu 7 · Star Finder", 8: "Menu 8 · Settings", 9: "Menu 9 · Self-test"}


def scenarios_for(menu=None):
    return [s for s in SCENARIOS if menu is None or s['menu'] == menu]


def get_scenario(sid):
    for s in SCENARIOS:
        if s['id'] == sid:
            return s
    raise KeyError(sid)


def _dist_nm(lat, lon, elat, elon):
    dlat = (lat - elat) * 60.0
    dlon = core.fold180(lon - elon) * 60.0 * math.cos(math.radians((lat + elat) / 2.0))
    return math.hypot(dlat, dlon)


def _sec_of_day(utc_text):
    # "21-12-2027 10:05:53.4" -> seconds since 00:00
    t = utc_text.split()[-1]
    h, m, s = t.split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def _row(chk, actual_text, ok, delta=None):
    exp = chk['expected']
    if isinstance(exp, tuple):
        exp_text = "%.4f, %.4f" % exp
    elif isinstance(exp, float):
        exp_text = "%g" % exp
    else:
        exp_text = str(exp)
    if chk.get('tol'):
        exp_text += " ±%g" % chk['tol']
    unit = chk.get('unit', '')
    return dict(label=chk['label'], expected=exp_text + (" " + unit if unit else ""),
                actual=actual_text + (" " + unit if unit and "(" not in actual_text and " " not in actual_text else ""),
                ok=bool(ok), delta=delta)


def _eval_result(chk, out):
    r = out['result']
    k = chk['key']
    exp = chk['expected']
    tol = chk.get('tol', 0.0)
    if k == 'abs_inter':
        v = abs(r['inter'])
        return _row(chk, "%.2f" % v, abs(v - exp) <= tol)
    if k == 'zn':
        v = r['zn']
        return _row(chk, "%.1f" % v, abs(core.fold180(v - exp)) <= tol)
    if k in ('cut', 'rms', 'shift', 'corr', 'dec', 'hc'):
        v = r[k]
        return _row(chk, "%.3f" % v, abs(v - exp) <= tol)
    if k == 'pos':
        d = _dist_nm(r['lat'], r['lon'], exp[0], exp[1])
        return _row(chk, "%.2f NM away" % d, d <= tol, d)
    if k == 'lat':
        d = (r['lat'] - exp) * 60.0
        return _row(chk, "%.4f° (diff %+.2f′)" % (r['lat'], d), abs(d) <= tol, d)
    if k == 'lon':
        d = core.fold180(r['lon'] - exp) * 60.0
        return _row(chk, "%.4f° (diff %+.2f′)" % (r['lon'], d), abs(d) <= tol, d)
    if k == 'lop_inter':
        for lop in r.get('lops', []):
            if lop['name'].lower().startswith(chk['name'].lower()):
                v = abs(lop['inter'])
                return _row(chk, "%.2f" % v, abs(v - exp) <= tol)
        return _row(chk, "No LOP", False)
    if k == 'warn':
        hit = any(exp.lower() in w.lower() for w in out['warnings'])
        return _row(chk, "yes" if hit else "no", hit)
    if k == 'lan_sec':
        v = _sec_of_day(r['lan_utc'])
        return _row(chk, r['lan_utc'].split()[-1], abs(v - exp) <= tol)
    if k == 'text':
        hit = exp in out['output']
        return _row(chk, exp if hit else "not found", hit)
    raise KeyError(k)


def _eval_finder(chk, f):
    k = chk['key']
    exp = chk['expected']
    tol = chk.get('tol', 0.0)
    if k == 'sun_alt':
        return _row(chk, "%.1f" % f['sun_alt'], abs(f['sun_alt'] - exp) <= tol)
    if k == 'sky':
        return _row(chk, f['sky'][0], f['sky'][0] == exp)
    if k == 'n_rows':
        return _row(chk, str(len(f['rows'])), len(f['rows']) == exp)
    if k == 'n_triples':
        return _row(chk, str(len(f['triples'])), len(f['triples']) == exp)
    if k == 'pair_names':
        p = f['pairs'][chk['index']]
        names = sorted([p['a']['name'], p['b']['name']])
        return _row(chk, " + ".join(names), names == sorted(exp))
    if k == 'triple_names':
        t = f['triples'][chk['index']]
        names = sorted(i['name'] for i in t['items'])
        return _row(chk, ", ".join(names), names == sorted(exp))
    if k == 'triple_q':
        q = f['triples'][chk['index']]['q']
        return _row(chk, "%.2f" % q, abs(q - exp) <= tol)
    raise KeyError(k)


def evaluate_outcome(sc, outcome):
    """Compare a result produced by a GUI form (filled from scenario `sc`) with its checks."""
    rows = []
    for chk in sc['checks']:
        if chk['key'] == 'link_names':
            continue
        try:
            rows.append(_eval_result(chk, outcome))
        except Exception as exc:
            rows.append(_row(chk, "could not read (%s)" % exc.__class__.__name__, False))
    return rows


def _fill_link_sights(option, sc):
    """Finder option -> sight specs with the scenario's Hs values (matched by body)."""
    date, hms = sc['params']['date'], sc['params']['hms']
    pre = sv.sights_from_finder(option, date, hms)
    have = {(s['body'], s['idx']): s for s in sc['sights']}
    out = []
    for p in pre:
        s = have.get((p['body'], p['idx']))
        if s is None:
            return None
        out.append(s)
    return out


def run_scenario(sc):
    """Execute one scenario.  Returns dict(id, ok, rows, outcome, error)."""
    rows = []
    outcome = None
    err = None
    try:
        mode = sc['mode']
        if mode in ('single', 'fix2', 'meridian', 'polar', 'lan', 'multi', 'selftest'):
            outcome = sv.run_mode(mode, sc.get('settings'), sc.get('sights'), sc.get('params'))
            if outcome['error']:
                err = outcome['error']
            if outcome['unmatched']:
                rows.append(_row(dict(label="No unexpected prompts", expected="no", tol=0),
                                 ", ".join(outcome['unmatched']), False))
            for chk in sc['checks']:
                if err:
                    break
                rows.append(_eval_result(chk, outcome))
        elif mode == 'finder':
            f = sv.finder(sc['settings'], sc['params']['date'], sc['params']['hms'])
            outcome = dict(finder=f)
            for chk in sc['checks']:
                rows.append(_eval_finder(chk, f))
        elif mode in ('link2', 'link6'):
            f = sv.finder(sc['settings'], sc['params']['date'], sc['params']['hms'])
            opts = f['pairs'] if mode == 'link2' else f['triples']
            opt = opts[sc['params']['option']]
            names = [opt['a']['name'], opt['b']['name']] if mode == 'link2' else [i['name'] for i in opt['items']]
            sights = _fill_link_sights(opt, sc)
            for chk in sc['checks']:
                if chk['key'] == 'link_names':
                    rows.append(_row(chk, ", ".join(sorted(names)), sorted(names) == sorted(chk['expected'])))
            if sights is None:
                err = "No Hs data for transferred bodies"
            else:
                outcome = sv.run_mode('fix2' if mode == 'link2' else 'multi', sc['settings'], sights,
                                      dict(sog=0))
                err = outcome['error']
                for chk in sc['checks']:
                    if chk['key'] != 'link_names' and not err:
                        rows.append(_eval_result(chk, outcome))
        elif mode.startswith('settings_'):
            rows = _run_settings(sc)
        else:
            err = "Unknown scenario mode: " + mode
    except Exception as exc:       # keep the Test Center alive
        import traceback
        err = traceback.format_exc()
    ok = err is None and bool(rows) and all(r['ok'] for r in rows)
    return dict(id=sc['id'], title=sc['title'], ok=ok, rows=rows, outcome=outcome, error=err, scenario=sc)


def _run_settings(sc):
    mode = sc['mode']
    st = sv.merge_settings(sc['settings'])
    rows = []
    chks = sc['checks']
    if mode == 'settings_dr':
        with tempfile.TemporaryDirectory() as tmpdir:
            path = os.path.join(tmpdir, "settings.json")
            sv.save_settings(st, path)
            back = sv.load_settings(path)
        for chk in chks:
            if chk['key'] == 'lat':
                d = (back['lat'] - chk['expected']) * 60
                rows.append(_row(chk, "%.4f" % back['lat'], abs(d) <= chk['tol'], d))
            elif chk['key'] == 'lon':
                d = (back['lon'] - chk['expected']) * 60
                rows.append(_row(chk, "%.4f" % back['lon'], abs(d) <= chk['tol'], d))
    elif mode == 'settings_corr':
        sv.apply_settings(st)
        c1 = core.correct_hs(30.0, 3, 0.0, 0.0)
        st0 = dict(st, ie=0.0)
        sv.apply_settings(st0)
        c0 = core.correct_hs(30.0, 3, 0.0, 0.0)
        for chk in chks:
            if chk['key'] == 'ie_effect':
                v = (c1['ho'] - c0['ho']) * 60.0
                rows.append(_row(chk, "%.3f" % v, abs(v - chk['expected']) <= chk['tol']))
            elif chk['key'] == 'dip':
                rows.append(_row(chk, "%.2f" % c1['dip'], abs(c1['dip'] - chk['expected']) <= chk['tol']))
    elif mode == 'settings_time':
        jd = sv.clock_to_jd(sc['params']['date'], sc['params']['hms'], st)
        base = core.get_jd(sc['params']['date'][2], sc['params']['date'][1], sc['params']['date'][0], 0, 0, 0)
        v = (jd - base) * 86400.0
        for chk in chks:
            rows.append(_row(chk, "%.2f" % v, abs(v - chk['expected']) <= chk['tol']))
    elif mode == 'settings_arthor':
        sv.apply_settings(st)
        c = core.correct_hs(60.0 + 2.0 / 60.0, 3, 0.0, 0.0)
        for chk in chks:
            if chk['key'] == 'ha_deg':
                rows.append(_row(chk, "%.4f" % c['ha'], abs(c['ha'] - chk['expected']) <= chk['tol']))
            elif chk['key'] == 'dip':
                rows.append(_row(chk, "%.2f" % c['dip'], abs(c['dip'] - chk['expected']) <= chk['tol']))
    elif mode == 'settings_solar_ie':
        p = sc['params']
        res = sv.calc_solar_ie(p['off_arc'], p['on_arc'], p.get('date'))
        for chk in chks:
            v = res[chk['key']]
            rows.append(_row(chk, "%+.2f" % v if chk['key'] == 'ie' else "%.2f" % v,
                             abs(v - chk['expected']) <= chk['tol']))
    return rows


def run_all(menu=None, progress=None):
    results = []
    todo = scenarios_for(menu)
    for i, sc in enumerate(todo):
        results.append(run_scenario(sc))
        if progress:
            progress(i + 1, len(todo), results[-1])
    return results


def summary(results):
    ok = sum(1 for r in results if r['ok'])
    return dict(total=len(results), passed=ok, failed=len(results) - ok)
