"""Scan every module PDF for common typos and digit-word collisions (e.g. "2the")."""
import pymupdf as fitz, re
from pathlib import Path
import sys as _sys
from pathlib import Path as _P
_sys.path.insert(0, str(_P(__file__).resolve().parents[1]))
from course import CFG, COURSE, OUT, REVIEW, DESK
C=COURSE
pat=re.compile(r"(?<![A-Za-z0-9])\d(the|and|is|of|for|to|when|then|with)\b|\b(teh|recieve|seperate|occured|definately|lenght|heigth|verticle|asymptope|parabolla|thier|wich|  the the|the the|a a )\b",re.I)
for i,m in enumerate(sorted(p for p in C.iterdir() if p.is_dir()),1):
    n=0
    for p in sorted(m.rglob("*.pdf")):
        for k,pg in enumerate(fitz.open(p)):
            t=pg.get_text()
            for x in pat.finditer(t):
                n+=1
                if n<=12: print(f"M{i}", p.relative_to(m), "p",k+1, repr(t[max(0,x.start()-40):x.end()+30]))
    print(f"M{i} hits",n)
