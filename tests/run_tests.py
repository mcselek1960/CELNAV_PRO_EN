"""Console test report (no Kivy): python3 tests/run_tests.py [menu] [-v]"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
APP_DIR = HERE.parent if (HERE.parent / "celnav_scenarios.py").is_file() else HERE
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

import celnav_scenarios as scn

args = [a for a in sys.argv[1:] if not a.startswith('-')]
menu = int(args[0]) if args else None
results = scn.run_all(menu)
for r in results:
    print(("PASS " if r['ok'] else "FAIL ") + r['id'] + "  " + r['title'])
    for row in r['rows']:
        if not r['ok'] or "-v" in sys.argv:
            print("      %-34s expected %-26s actual %s %s" % (row['label'], row['expected'], row['actual'], "" if row['ok'] else "  <-- FAIL"))
    if r['error']:
        print("      ERROR:", r['error'].strip().splitlines()[-1])
s = scn.summary(results)
print("\n%d/%d scenarios passed" % (s['passed'], s['total']))
sys.exit(0 if s['failed'] == 0 else 1)
