"""Per-operation CPU timings of the UI (run with: xvfb-run -a python3 tests/perf_check.py)."""
import os, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent
APP_DIR = HERE.parent if (HERE.parent / "main.py").is_file() else HERE
sys.path.insert(0, str(APP_DIR))
os.environ["KIVY_NO_ARGS"]="1"
from kivy.config import Config
Config.set("graphics","width","360"); Config.set("graphics","height","760"); Config.set("graphics","resizable","0")
Config.set("kivy","log_level","error"); Config.set("graphics","maxfps","0"); Config.set("graphics","vsync","0")
from kivy.clock import Clock
from kivy.base import EventLoop
import main as M, celnav_scenarios as scn
app=M.CelNavApp(); app.sync=True
def cpu(fn,n=1):
    t=time.process_time()
    for _ in range(n): fn()
    return (time.process_time()-t)*1000/n
def frame(): Clock.tick(); EventLoop.idle()
def run(dt):
    for _ in range(6): frame()
    out={}
    app.open_scenario(scn.get_scenario("M6-A"))
    for _ in range(8): frame()
    f=app.screens["multi"]
    out["idle frame, multi form (4 sight cards)"]=cpu(frame,15)
    def scr(i=[0]):
        i[0]+=1; f.sv.scroll_y=1-(i[0]%25)/25.0; frame()
    out["scroll frame, multi form"]=cpu(scr,40)
    fld=f.cards[0].fields()[0]
    out["keypad attach"]=cpu(lambda:(fld.on_release(),frame()))
    out["key press + frame"]=cpu(lambda:(app.keypad.press("7"),frame()),20)
    out["keypad dismiss"]=cpu(lambda:(app.keypad.dismiss(),frame()))
    out["card.update_preview"]=cpu(lambda:f.cards[0].update_preview(),20)
    out["collect_fields"]=cpu(lambda:f.fields(),20)
    out["add sight card"]=cpu(lambda:(f.add_card(),frame()))
    out["submit(): compute+result build (sync)"]=cpu(lambda:(f.submit(),frame()))
    app.go_home()
    for _ in range(4): frame()
    out["open Test Center (first time)"]=cpu(lambda:(app.open_menu("tests"),frame(),frame()))
    tc=app.screens["tests"]
    out["Test Center: one 'Run'"]=cpu(lambda:(tc.run_one(scn.get_scenario("M1-1")),frame()))
    out["Test Center: 'All' filter"]=cpu(lambda:(tc.seg.select(0),frame()))
    out["Test Center: run_all"]=cpu(lambda:(tc.run_all(),frame()))
    app.go_home()
    out["build star picker (once, pre-warmed)"]=cpu(lambda: app.star_picker())
    out["open star picker (reused)"]=cpu(lambda:(app.star_picker().present(lambda i:None),frame()))
    out["star picker: filter South"]=cpu(lambda:(app.star_picker().seg_f.select("G"),frame()))
    out["star picker: filter All"]=cpu(lambda:(app.star_picker().seg_f.select("all"),frame()))
    for k,v in out.items(): print("%-44s %7.1f ms CPU"%(k,v))
    app.stop()
app.bind(on_start=lambda *_: Clock.schedule_once(run,0.8)); app.run()
