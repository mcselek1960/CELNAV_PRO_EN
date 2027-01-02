"""CELNAV service layer (no Kivy).

Used by the Android GUI, the scenario runner and the unit tests, so every
number the phone shows can be reproduced and checked on a PC.

The calculation modes of celnav_core still talk through input()/print(); this
module drives them with a scripted Session (answers keyed by prompt label), so
the GUI forms, the guided tests and the unit tests all use exactly one code
path."""
import builtins
import collections
import datetime
import json
import os
import re
import threading
import traceback

CORE_LOCK = threading.RLock()

builtins.__CELNAV_TEST__ = True          # import the core without starting main()
import celnav_core as core               # noqa: E402
del builtins.__CELNAV_TEST__

try:
    import ti_draw                        # noqa: E402
except Exception:                         # pragma: no cover
    ti_draw = None

APP_NAME = "CelNAV_Pro"
APP_VERSION = "4.0"
APP_AUTHOR = "Müfitcan Selek"
APP_CALLSIGN = "TA1MFT"

DEFAULT_SETTINGS = dict(lat=41.0, lon=28.0, ie=0.0, eye=0.0, pres=1010.0,
                        temp=18.0, zone=0.0, werr=0.0, sf_link=1, night_red=0,
                        art_hor=0)

SETTINGS_RANGES = dict(ie=(-60.0, 60.0), eye=(0.0, 100.0), pres=(800.0, 1100.0),
                       temp=(-50.0, 60.0), zone=(-14.0, 14.0),
                       werr=(-3600.0, 3600.0))

BODY_LABELS = {1: "Sun", 2: "Moon", 3: "Polaris", 4: "Star", 5: "Planets"}
PLANET_LABELS = ("Venus", "Mars", "Jupiter", "Saturn")

STAR_INFO = {
    "Alpheratz": ("Andromeda", 2.1, "Northeast corner of the Great Square of Pegasus"),
    "Aldebaran": ("Taurus", 0.9, "Orange; fiery eye of Taurus's V shape"),
    "Rigel": ("Orion", 0.1, "Blue-white; lower-right foot of Orion"),
    "Betelgeuse": ("Orion", 0.5, "Reddish; upper-left shoulder of Orion"),
    "Sirius": ("Canis Major", -1.5, "Brightest star at night; below Orion"),
    "Regulus": ("Leo", 1.4, "Base of the sickle shape"),
    "Arcturus": ("Boötes", 0.0, "Orange; along the handle extension of Big Dipper"),
    "Vega": ("Lyra", 0.0, "Bright blue-white corner of the Summer Triangle"),
    "Altair": ("Aquila", 0.8, "Southern tip of the Summer Triangle"),
    "Achernar": ("Eridanus", 0.5, "Bright alone in the south"),
    "Acrux": ("Crux", 0.8, "Bottom tip of the cross's long arm"),
    "Alnair": ("Grus", 1.7, "Brightest star of Grus"),
    "Ankaa": ("Phoenix", 2.4, "Brightest star of Phoenix"),
    "Atria": ("Triangulum Australe", 1.9, "Brightest corner of Triangulum Australe"),
    "Avior": ("Carina", 1.9, "Southeast of Canopus"),
    "Canopus": ("Carina", -0.7, "Second brightest star after Sirius"),
    "Fomalhaut": ("Piscis Austrinus", 1.2, "Solitary bright star on the southern horizon"),
    "Gacrux": ("Crux", 1.6, "Top tip of the cross; orange-red"),
    "Hadar": ("Centaurus", 0.6, "One of the two pointers to the Southern Cross"),
    "Kaus Australis": ("Sagittarius", 1.9, "Brightest star of Sagittarius's \"teapot\""),
    "Miaplacidus": ("Carina", 1.7, "South of Carina"),
    "Mimosa": ("Crux", 1.3, "On the cross's horizontal arm"),
    "Peacock": ("Pavo", 1.9, "Sole bright star of Pavonis"),
    "Rigil Kentaurus": ("Centaurus", 0.0, "Pointer pair with Hadar"),
    "Suhail": ("Vela", 2.2, "In Vela, northwest of Carina"),
    "Sigma Octantis": ("Octans", 5.5, "Near the south celestial pole; very faint"),
}


def star_catalog():
    out = []
    for i, st in enumerate(core.STARS):
        con, mag, hint = STAR_INFO.get(st[0], ("", 9.9, ""))
        out.append(dict(idx=i, number=i + 1, name=st[0], con=con, mag=mag,
                        hint=hint, ra=st[1] / 15.0, dec=st[2],
                        hem="K" if st[2] >= 0 else "G"))
    return out


def body_title(body, idx):
    return core.body_name(body, idx)


def dms(deg):
    d, m, s = core.deg_to_dms(abs(deg))
    return int(d), int(m), round(float(s), 1)


def dms_to_deg(d, m, s):
    return float(d) + float(m) / 60.0 + float(s) / 3600.0


def fmt_lat(lat):
    return core.fmt_dms(lat, " N", " S").replace(core.DEG, "°")


def fmt_lon(lon):
    return core.fmt_dms(lon, " E", " W").replace(core.DEG, "°")


def merge_settings(st=None):
    out = dict(DEFAULT_SETTINGS)
    if st:
        out.update(st)
    return out


def validate_settings(st):
    bad = []
    if not -90.0 <= st['lat'] <= 90.0:
        bad.append(("lat", "Latitude must be in -90° .. +90° (90°S – 90°N)"))
    if not -180.0 <= st['lon'] <= 180.0:
        bad.append(("lon", "Longitude must be in -180° .. +180° (180°W – 180°E)"))
    for key, (lo, hi) in SETTINGS_RANGES.items():
        if not lo <= float(st[key]) <= hi:
            bad.append((key, "Must be in %s .. %s" % (lo, hi)))
    return bad


def apply_settings(st):
    st = merge_settings(st)
    S = core.S
    S.update(Y=2027, M=1, D=1, h=13, m=0, s=0.0, hs=0.0, body=1, limb=1,
             star=1, planet=1, sog=0.0, cog=0.0)
    S.update(lat=float(st['lat']), lon=float(st['lon']), ie=float(st['ie']),
             eye=float(st['eye']), pres=float(st['pres']),
             temp=float(st['temp']), zone=float(st['zone']),
             werr=float(st['werr']), sf_link=int(st['sf_link']),
             art_hor=int(st.get('art_hor', 0)))
    return st


def clock_to_jd(date, hms, st):
    st = merge_settings(st)
    D, M, Y = date
    jd = core.get_jd(Y, M, D, hms[0], hms[1], hms[2])
    return jd - (float(st['zone']) * 3600.0 + float(st['werr'])) / 86400.0


def watch_now(settings, utc=None):
    """Date/time the user's watch shows now."""
    st = merge_settings(settings)
    utc = utc or datetime.datetime.now(datetime.timezone.utc)
    return utc + datetime.timedelta(hours=float(st['zone']), seconds=float(st['werr']))


def solar_now(lon, utc=None):
    """Local (mean) solar date/time at a longitude, as LAN Time expects."""
    utc = utc or datetime.datetime.now(datetime.timezone.utc)
    return utc + datetime.timedelta(hours=lon / 15.0)


def date_tuple(t):
    return (t.day, t.month, max(1900, min(2049, t.year)))


def jd_text(jd):
    return core.fmt_utc(jd)


def calc_solar_ie(off_arc, on_arc, date=None):
    """Compute sextant Index Error (IE) from Sun upper/lower limb readings (arcmin).

    off_arc: positive dial reading off the arc (').
    on_arc:  positive dial reading on the arc (').
    Returns dict(ie, sd_obs, sd_alm, diff_sd)."""
    off_v = float(off_arc)
    on_v = float(on_arc)
    ie = (off_v - on_v) / 2.0
    sd_obs = (off_v + on_v) / 4.0
    sd_alm = None
    diff_sd = None
    if date is not None:
        D, M, Y = date
        jd = core.get_jd(int(Y), int(M), int(D), 12, 0, 0.0)
        _, _, sd_deg, _ = core.almanac_jd(1, jd)
        sd_alm = sd_deg * 60.0
        diff_sd = sd_obs - sd_alm
    return dict(ie=round(ie, 2), sd_obs=round(sd_obs, 2),
                sd_alm=round(sd_alm, 2) if sd_alm is not None else None,
                diff_sd=round(diff_sd, 2) if diff_sd is not None else None)


class SessionError(Exception):
    pass


_QUIET_LABELS = ("Press Enter", "Enter=options", "Enter=next", "Enter for next stars",
                 "Enter for more")


def prompt_label(prompt):
    t = prompt.strip()
    if t.endswith(":"):
        t = t[:-1].rstrip()
    return re.sub(r"\s*\[[^\]]*\]\s*$", "", t)


class Session:
    def __init__(self, answers=None, max_reads=600):
        self.queues = {}
        for key, vals in (answers or {}).items():
            self.queues[key] = collections.deque(str(v) for v in vals)
        self.out = []
        self.reads = 0
        self.max_reads = max_reads
        self.unmatched = []
        self.log = []

    def write(self, text):
        self.out.append(str(text))

    def read(self, prompt):
        self.reads += 1
        if self.reads > self.max_reads:
            raise SessionError("Too many prompts: flow stalled (%s)" % prompt.strip())
        label = prompt_label(prompt)
        q = self.queues.get(label)
        if q:
            val = q.popleft()
            self.log.append((label, val))
            return val
        if label not in _QUIET_LABELS:
            self.unmatched.append(label)
        self.log.append((label, ""))
        return ""

    def text(self):
        return "".join(self.out)


class _AnswerBook(dict):
    def __missing__(self, key):
        self[key] = []
        return self[key]


TR_NAMES = {"Sun": "Sun", "Moon": "Moon", "Venus": "Venus", "Mars": "Mars",
            "Jupiter": "Jupiter", "Saturn": "Saturn"}

_TR_WARN = [
    ("bad sight not identified", "The faulty sight cannot be singled out — check all of them"),
    ("LOW ALT", "Low altitude (below 5°): use with caution"),
    ("NEAR ZENITH", "Very close to zenith (above 87°): use with caution"),
    ("INT > 25 NM", "Intercept over 25 NM — re-plot with a better DR"),
    ("Sun alt", "Sun above horizon at DR: observing star/planet in daylight?"),
    ("daylight", "Star/planet may be observed in daylight — check the time"),
    ("span > 10 min", "Over 10 min between sights — measure closer together"),
    ("scatter > 2", "Spread exceeds 2′ across sights"),
    ("gap > 8 h", "Over 8 h between sights — weak running fix"),
    ("span > 8 h", "Over 8 h between sights — weak running fix"),
    ("almost parallel", "Error: LOPs nearly parallel — cannot compute fix"),
    ("weak cut", "Poor cut angle (30°–150° ideal)"),
    ("no solution", "Error: no solution (poor cut)"),
    ("not converged", "Solver did not converge — check inputs"),
    ("fix far from DR", "Fix is >60 NM from DR — check date, time, limb, and signs"),
    ("latitude > 90", "Error: latitude exceeds 90°"),
    ("differs >2 deg", "Computed latitude differs from DR by more than 2°"),
    ("motion shift > 30", "Error: motion shift exceeds 30 minutes — use running fix"),
    ("Near zenith", "Too close to zenith: motion correction not applied"),
    ("Sigma Octantis is faint", "Sigma Octantis is faint (~5.5 mag): hard to spot naked-eye"),
    ("large scatter", "Large spread between LOPs — check time, limb, body, and Hs"),
    ("weak geometry", "Error: weak LOP geometry (azimuths too close)"),
    ("Altitude too low", "Error: altitude too low for refraction"),
    ("Invalid date", "Error: invalid date"),
    ("after midnight", "Midnight crossed: date set to +1 day"),
]


def tr_name(name):
    return TR_NAMES.get(name, name)


def tr_warning(text):
    for key, msg in _TR_WARN:
        if key in text:
            return msg
    return text


def _warnings_from(text):
    keys = ("WARN", "Error", "LOW ALT", "NEAR ZENITH", "INT >", "not visible",
            "Note:", "Altitude too low", "Invalid", "daylight", "Near zenith", "after midnight")
    out = []
    for line in text.splitlines():
        s = line.strip()
        if s and any(s.startswith(k) or k in s for k in keys):
            out.append(s)
    return out


def sight_spec(body, idx, date, hms, hs, limb=1, readings=None):
    rd = readings or [dict(t=tuple(hms), hs=tuple(hs))]
    return dict(body=int(body), idx=int(idx), date=tuple(date),
                readings=rd, limb=int(limb))


def _add_sight_answers(ans, sp, with_readings=True):
    D, M, Y = sp['date']
    ans['Day'].append(D)
    ans['Month'].append(M)
    ans['Year'].append(Y)
    if with_readings:
        ans['Readings (1-5)'].append(len(sp['readings']))
    for r in sp['readings']:
        h, m, s = r['t']
        ans['Hour'].append(h)
        ans['Min'].append(m)
        ans['Sec'].append(s)
        d, mm, ss = r['hs']
        ans['Hs deg'].append(d)
        ans['Hs min'].append(mm)
        ans['Hs sec'].append(ss)
    if sp['body'] in (1, 2):
        ans['Limb 1=Lower 2=Upper'].append(sp.get('limb', 1))
    ans['1=OK 2=Re-enter 0=Cancel'].append(1)


def _motion(ans, params):
    sog = float(params.get('sog', 0) or 0)
    ans['Speed knots (0=stationary)'].append(sog)
    if sog > 0:
        ans['Course deg'].append(float(params.get('cog', 0) or 0))


def _preset(sp):
    return (sp['body'], sp['idx'])


def run_mode(mode, settings=None, sights=None, params=None):
    with CORE_LOCK:
        params = params or {}
        sights = sights or []
        st = apply_settings(settings)
        ans = _AnswerBook()
        ans['1=Use 2=Change'] = [1]
        ans['Set as new DR? 1=Yes 2=No'] = [2]
        ans['Set DR lat? 1=Yes 2=No'] = [2]
        ans['Set DR: 0=No 1=Lat 2=Lat+Lon'] = [0]
        ans['1=Continue 0=Cancel'] = [1]
        ans['1=Re-enter 0=Cancel'] = [0]
        runner = None
        if mode == 'single':
            _add_sight_answers(ans, sights[0])
            runner = lambda: core.mode_single(preset=_preset(sights[0]))
        elif mode == 'fix2':
            for sp in sights[:2]:
                _add_sight_answers(ans, sp)
            _motion(ans, params)
            pre = tuple(_preset(sp) for sp in sights[:2])
            runner = lambda: core.mode_fix(preset=pre)
        elif mode == 'meridian':
            _add_sight_answers(ans, sights[0], with_readings=False)
            if params.get('bearing') in (1, 2):
                ans['Body bearing 1=South 2=North'].append(params['bearing'])
            _motion(ans, params)
            runner = lambda: core.mode_lan(preset=_preset(sights[0]))
        elif mode == 'polar':
            _add_sight_answers(ans, sights[0])
            runner = core.mode_polaris
        elif mode == 'lan':
            D, M, Y = params['date']
            ans['Day'].append(D)
            ans['Month'].append(M)
            ans['Year'].append(Y)
            runner = core.mode_lan_time
        elif mode == 'multi':
            k = len(sights)
            for sp in sights:
                _add_sight_answers(ans, sp)
            _motion(ans, params)
            pre = tuple(_preset(sp) for sp in sights)
            runner = lambda: core.mode_multi(k, preset=pre)
        elif mode == 'selftest':
            runner = core.self_test
        else:
            raise ValueError("unknown mode %r" % mode)

        sess = Session(ans)
        core.ANDROID_UI = sess
        core.RESULT.clear()
        if ti_draw is not None:
            ti_draw.clear()
        err = None
        try:
            runner()
        except Exception:
            err = traceback.format_exc()
        finally:
            core.ANDROID_UI = None
        text = sess.text()
        plot = list(ti_draw._commands) if ti_draw is not None else []
        result = dict(core.RESULT)
        if 'lops' in result:
            result['lops'] = [dict(x) for x in result['lops']]
        ok = err is None and bool(result or mode == 'selftest')
        warnings = _warnings_from(text)
        if not result and mode != 'selftest' and err is None:
            err = "Calculation produced no result: " + (warnings[0] if warnings else "check inputs")
            ok = False
        return dict(ok=ok, mode=mode, result=result, output=text, warnings=warnings,
                    warnings_tr=[tr_warning(w) for w in warnings],
                    plot=plot, error=err, unmatched=list(sess.unmatched),
                    settings=st)


def sky_state(sun_alt):
    if sun_alt > -3.0:
        return "day", "Daylight — Sun, Moon, and Venus only"
    if sun_alt > -6.0:
        return "civil", "Civil twilight — bright stars"
    if sun_alt >= -12.0:
        return "nautical", "Nautical twilight — best sighting window"
    return "dark", "Dark sky — horizon may be hard to define"


def _ptype(body):
    return {1: "S", 2: "M", 5: "P"}.get(body, "*")


def finder(settings, date, hms):
    with CORE_LOCK:
        st = apply_settings(settings)
        D, M, Y = date
        jd = core.utc_jd(Y, M, D, hms[0], hms[1], hms[2])
        rows = []

        def add(b, si):
            gha, dec, sd_, hp_ = core.almanac_jd(b, jd, si)
            hc, zn = core.sight_red(st['lat'], st['lon'], gha, dec)
            rows.append((core.body_name(b, si), hc, zn, b, si))

        for b in (1, 2, 3):
            add(b, 0)
        for si in range(len(core.PL_NAMES)):
            add(5, si)
        for si in range(len(core.STARS)):
            add(4, si)
        sun_alt = rows[0][1]
        day = sun_alt > -3.0
        vis = [r for r in rows if r[1] >= 10.0 and
               (not day or r[3] in (1, 2) or (r[3] == 5 and r[4] == 0))]
        vis.sort(key=lambda r: -r[1])
        fo = core.finder_options(vis, day)
        cat = {c['idx']: c for c in star_catalog()}

        def info(r):
            con = ""
            hem = core.body_hemisphere(r[3], r[4]) or ""
            if r[3] == 4:
                con = cat[r[4] % len(core.STARS)]['con']
            elif r[3] == 3:
                con = "Ursa Minor"
            limb = 1 if r[3] in (1, 2) else 3
            hs_est = estimated_hs(st, r[3], r[4], jd, limb)
            return dict(name=r[0], label=tr_name(r[0]), hc=r[1], hs=hs_est,
                        zn=r[2], body=r[3], idx=r[4], type=_ptype(r[3]), con=con,
                        hem={"North": "K", "South": "G"}.get(hem, ""))

        day_planets = [info(r) for r in rows if r[3] == 5 and r[1] > 0.0]

        cand = fo['cand']
        pairs = []
        for (i, j, cut) in fo['pairs']:
            pairs.append(dict(a=info(cand[i]), b=info(cand[j]), cut=cut))
        triples = []
        for (i, j, l, q, mn) in fo['triples']:
            triples.append(dict(items=[info(cand[i]), info(cand[j]), info(cand[l])],
                                q=q, min_cut=mn))
        weak = None
        if fo['weak']:
            i, j, cut = fo['weak']
            weak = dict(a=info(cand[i]), b=info(cand[j]), cut=cut)
        return dict(utc=core.fmt_utc(jd), sun_alt=sun_alt, sky=sky_state(sun_alt),
                    day=day, rows=[info(r) for r in vis], pairs=pairs,
                    triples=triples, weak=weak, day_planets=day_planets)


def estimated_hs(settings, body, idx, jd, limb=1):
    with CORE_LOCK:
        st = apply_settings(settings)
        gha, dec, sd, hp = core.almanac_jd(body, jd, idx)
        ho, zn = core.sight_red(st['lat'], st['lon'], gha, dec)
        hs = ho
        for _ in range(30):
            c = core.correct_hs(hs, limb, sd, hp)
            if c is None:
                break
            hs += ho - c['ho']
        # artificial horizon: do not clamp, the caller must see an impossible reading
        if not st.get('art_hor', 0):
            hs = min(90.0, hs)
        return max(0.0, hs)


def sights_from_finder(option, date, hms, settings=None):
    items = option['items'] if 'items' in option else [option['a'], option['b']]
    jd = clock_to_jd(date, hms, settings) if settings is not None else None
    out = []
    for it in items:
        limb = 1 if it['body'] in (1, 2) else 3
        hs = (0, 0, 0.0)
        est = False
        if jd is not None:
            value = estimated_hs(settings, it['body'], it['idx'], jd, limb)
            if value <= core.hs_limit(merge_settings(settings)['art_hor']):
                hs = dms(value)
                est = True
            else:
                hs = ("", "", "")      # beyond the sextant: leave empty
        out.append(dict(body=it['body'], idx=it['idx'], date=tuple(date),
                        readings=[dict(t=tuple(hms), hs=hs)], limb=limb,
                        est=est))
    return out


def save_settings(st, path):
    data = merge_settings(st)
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(data, f)
    os.replace(tmp, path)


def load_settings(path):
    try:
        with open(path) as f:
            data = json.load(f)
    except Exception:
        return merge_settings()
    out = merge_settings()
    for key in out:
        if key in data:
            try:
                out[key] = type(out[key])(data[key])
            except Exception:
                pass
    return out


def sky_report(settings, sights):
    with CORE_LOCK:
        st = apply_settings(settings)
        out = []
        for sp in sights:
            D, M, Y = sp['date']
            h, m, sec = sp['readings'][0]['t']
            jd = core.utc_jd(Y, M, D, h, m, sec)
            g, d, _, _ = core.almanac_jd(sp['body'], jd, sp['idx'])
            alt, zn = core.sight_red(st['lat'], st['lon'], g, d)
            gs, ds, _, _ = core.almanac_jd(1, jd)
            salt, _ = core.sight_red(st['lat'], st['lon'], gs, ds)
            issues = []
            if sp['body'] == 1 and alt < 5.0:
                issues.append("Sun too close to horizon")
            if sp['body'] not in (1, 2) and salt > -3.0:
                issues.append("star/planet in daylight (Sun %.0f°)" % salt)
            if alt < 10.0 or alt > 80.0:
                issues.append("altitude %.0f° (10–80° recommended)" % alt)
            out.append(dict(name=core.body_name(sp['body'], sp['idx']), alt=alt, sun=salt, issues=issues))
        return out
