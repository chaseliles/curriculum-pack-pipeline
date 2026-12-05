"""Sanity-check packaged zips: size, entry count, top-level folders, and anything that should never ship."""
import sys as _sys
from pathlib import Path as _P
_sys.path.insert(0, str(_P(__file__).resolve().parents[1]))
from course import CFG, COURSE, OUT, REVIEW, DESK
import zipfile,glob,os
for z in sorted(glob.glob(str(OUT/"zips"/"*.zip"))):
    n=[x.replace("\\","/") for x in zipfile.ZipFile(z).namelist()]; tops={x.split("/")[0] for x in n}
    bad=[x for x in n if x.lower().endswith(".zip") or "_build" in x or "- old" in x.lower()]
    print(os.path.basename(z), round(os.path.getsize(z)/2**20,1),"MB", len(n),"entries", sorted(tops), "bad:",bad[:3])
