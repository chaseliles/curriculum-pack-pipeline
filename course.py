"""Shared course configuration.

Everything course-specific (folder names, module titles, store name, listing
wording) lives in course.json so the tools stay generic. Paths in course.json
are relative to the repo root unless absolute. Override the config file with
the COURSE_CONFIG environment variable.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CONFIG_PATH = Path(os.environ.get("COURSE_CONFIG", ROOT / "course.json"))
if not CONFIG_PATH.is_file():
    CONFIG_PATH = ROOT / "course.example.json"

CFG = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))


def _path(key: str, default: str) -> Path:
    p = Path(CFG.get(key, default))
    return p if p.is_absolute() else (ROOT / p)


COURSE = _path("course_dir", "sample-course")
OUT = _path("out_dir", "out")
DESK = _path("desk_dir", "desk")
REVIEW = _path("review_dir", "review")
PRICES = _path("prices_file", "prices.json")

STORE_NAME = CFG.get("store", "My Store")
SUBJECT = CFG.get("subject", "Course")
GRADES = CFG.get("grades", "")
DISCLAIMER = CFG.get("disclaimer", "")
KEYWORDS = CFG.get("keywords", "")
BUNDLE = CFG.get("bundle", {"sku": "bundle", "title": f"{SUBJECT} Full Year"})

# (sku, number, folder, zip title, short phrase)
MODULES = tuple(
    (m["sku"], int(m["number"]), m["folder"], m["title"], m.get("phrase", m["title"]))
    for m in CFG["modules"]
)
