[app]
title = CelNAV_Pro
package.name = celnavpro
package.domain = org.celnav
source.dir = .
source.include_exts = py,txt,json,ttf
source.include_patterns = data/fonts/*.ttf
source.exclude_dirs = tests,shots,bin,.buildozer,__pycache__
source.exclude_patterns = run_tests.py,gui_shots.py,touch_audit.py,perf_check.py,gen_*.py,make_*.py,kv_smoke.py,build_apk.sh,setup_wsl_test.sh
version = 4.0.0
requirements = python3,kivy
orientation = portrait
fullscreen = 0
android.minapi = 24
android.api = 36
android.build_tools_version = 36.0.0
android.archs = arm64-v8a
android.skip_update = True
p4a.branch = develop
android.ndk = 28c
android.release_artifact = apk
android.keystore = /home/canse/celnav_release.keystore
android.keystore_alias = celnav_key

[buildozer]
log_level = 2
warn_on_root = 1

