"""Sanity-check exported Lottie files: valid JSON, expected size, frame range and fps.

Usage: python tools/check_lottie.py lottie/*.json
"""
import json, os, sys

# expected frame counts at 48 fps (see Taskfile anicraft:ranges)
EXPECTED = {"walk": 48, "run": 24, "talk": 48, "shout": 48, "jump": 48, "eat": 72, "drink": 72}

bad = 0
for path in sys.argv[1:]:
    name = os.path.basename(path).removeprefix("pebble_").removesuffix(".json")
    try:
        d = json.load(open(path, encoding="utf-8"))
        frames = round(d["op"] - d["ip"])
        problems = []
        if (d["w"], d["h"]) != (600, 600):
            problems.append(f"size {d['w']}x{d['h']}")
        if round(d["fr"]) != 48:
            problems.append(f"fps {d['fr']}")
        if name in EXPECTED and frames != EXPECTED[name]:
            problems.append(f"frames {frames} (want {EXPECTED[name]})")
        status = "OK " if not problems else "BAD"
        bad += bool(problems)
        print(f"{status} {name:6} {d['w']}x{d['h']} {d['fr']:g}fps {frames:3} frames "
              f"{len(d.get('layers', []))} layers {os.path.getsize(path) // 1024} KB {', '.join(problems)}")
    except Exception as e:  # unreadable or not a Lottie file
        bad += 1
        print(f"BAD {name}: {e}")
sys.exit(1 if bad else 0)
