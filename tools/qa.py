"""Quality checks across every module: blank pages, flagged words, Versions A-D
consistency (page/item counts and text similarity), student/key pairing, and
folder structure compared with module 1. Writes review/qa.json and qa_summary.json."""
import pymupdf as fitz, json, re, sys, zipfile, difflib, collections
from pathlib import Path
import sys as _sys
from pathlib import Path as _P
_sys.path.insert(0, str(_P(__file__).resolve().parents[1]))
from course import CFG, COURSE, OUT, REVIEW, DESK
OUTDIR = REVIEW
MODS = sorted([p for p in COURSE.iterdir() if p.is_dir()])
BAD_WORDS = re.compile(r"\b(" + "|".join(re.escape(w) for w in CFG.get("flag_words", ["ISBN"])) + r")\b")
def norm(t): return re.sub(r"\s+"," ",re.sub(r"\d+","#",t)).strip()
def items(t): return len(re.findall(r"(?m)^\s*(\d{1,2})[.)]\s", t))
report = {}
def pdfinfo(p):
    d = {"pages":0}
    try:
        doc = fitz.open(p)
    except Exception as e:
        return {"error":str(e)}
    d["pages"]=doc.page_count
    blanks=[]; text=""; sizes=set(); fonts=collections.Counter()
    for i,pg in enumerate(doc):
        t = pg.get_text(); text += t + "\f"
        sizes.add((round(pg.rect.width),round(pg.rect.height)))
        pix = pg.get_pixmap(dpi=18, colorspace=fitz.csGRAY)
        s = pix.samples; nonwhite = sum(1 for b in s if b < 230)/max(1,len(s))
        if nonwhite < 0.004 and len(t.strip())<20: blanks.append(i+1)
        for f in pg.get_fonts(): fonts[f[3].split('+')[-1]]+=1
    d["blank_pages"]=blanks; d["sizes"]=sorted(sizes); d["fonts"]=dict(fonts.most_common(6))
    d["items"]=items(text); d["chars"]=len(text)
    bw = sorted(set(BAD_WORDS.findall(text)))
    if bw: d["flag_words"]=bw
    d["_text"]=text
    return d
for m in MODS:
    mr = {"files":{}, "issues":[]}
    for p in sorted(m.rglob("*")):
        if not p.is_file(): continue
        rel = p.relative_to(m).as_posix()
        if p.suffix.lower()==".pdf":
            mr["files"][rel]=pdfinfo(p)
        elif p.suffix.lower()==".pptx":
            try:
                z=zipfile.ZipFile(p); n=len([x for x in z.namelist() if re.match(r"ppt/slides/slide\d+\.xml$",x)])
                mr["files"][rel]={"slides":n}
            except Exception as e: mr["files"][rel]={"error":str(e)}
        else:
            mr["files"][rel]={"other":True}
    report[m.name]=mr
# version / key checks
for mn,mr in report.items():
    F=mr["files"]
    groups=collections.defaultdict(dict)
    for rel,d in F.items():
        mm=re.match(r"(.*)/(Keys/)?Version ([ABCD])( Key)?\.pdf$",rel)
        if mm: groups[mm.group(1)][("K" if mm.group(2) else "S")+mm.group(3)]=d
    vchk={}
    for g,vs in groups.items():
        row={}
        for kind in "SK":
            ds=[vs.get(kind+v) for v in "ABCD"]
            missing=[v for v,x in zip("ABCD",ds) if x is None]
            if missing: row[kind+"_missing"]=missing; continue
            row[kind+"_pages"]=[x["pages"] for x in ds]; row[kind+"_items"]=[x["items"] for x in ds]
            base=norm(ds[0]["_text"])
            row[kind+"_sim"]=[round(difflib.SequenceMatcher(None,base,norm(x["_text"]),autojunk=False).quick_ratio(),3) for x in ds[1:]]
        vchk[g]=row
    mr["versions"]=vchk
    # keys for non-version pdfs
    keyiss=[]
    for rel,d in F.items():
        if not rel.endswith(".pdf") or "/Keys/" in rel or "Version" in rel: continue
        if "/" not in rel: continue
        par,name=rel.rsplit("/",1)
        k=par+"/Keys/"+name[:-4]+" Key.pdf"
        if k in F:
            if F[k].get("items")!=d.get("items") or F[k].get("pages")!=d.get("pages"):
                keyiss.append([rel,d.get("pages"),d.get("items"),F[k].get("pages"),F[k].get("items")])
        elif re.search(r"(Warm-up|Guided Notes|Required Activity|Assignment|Exit Ticket|Basic Notes|Independent Learning)",rel):
            keyiss.append([rel,"NO KEY"])
    mr["key_mismatch"]=keyiss
# structure compare vs module 1
def pattern(rel):
    rel=re.sub(r"Topic \d+ - [^/]+","Topic N",rel)
    rel=re.sub(r"Lesson \d+ - [^/]+?( Key)?(\.pdf)?$",lambda x:"Lesson N"+(x.group(1) or "")+(x.group(2) or ""),rel)
    rel=re.sub(r"Lesson \d+ - [^/]+","Lesson N",rel)
    rel=re.sub(r"After Lesson \d+","After Lesson N",rel)
    rel=re.sub(r"Module \d+","Module N",rel); rel=re.sub(r"Topic \d+ Sub","Topic N Sub",rel)
    return rel
m1=MODS[0].name
p1=set(pattern(r) for r in report[m1]["files"])
for mn,mr in report.items():
    pm=set(pattern(r) for r in mr["files"])
    mr["missing_vs_m1"]=sorted(p1-pm); mr["extra_vs_m1"]=sorted(pm-p1)
    # per topic: lessons, basic notes count, skills practice count
    topics=collections.defaultdict(lambda: collections.Counter())
    for rel in mr["files"]:
        parts=rel.split("/")
        if parts[0].startswith("Topic"):
            t=parts[0]
            if len(parts)>2 and parts[1].startswith("Lesson") and parts[2]=="2 Guided Notes.pdf": topics[t]["lessons"]+=1
            if "Basic Notes" in rel and "Keys" not in rel: topics[t]["basic"]+=1
            if "Skills Practice" in rel and "Keys" not in rel: topics[t]["skills_versions"]+=1
            if rel.endswith(".pptx"): topics[t]["pptx"]+=1
    mr["topics"]={k:dict(v) for k,v in topics.items()}
    # per-lesson completeness
    lessons=collections.defaultdict(set)
    for rel in mr["files"]:
        parts=rel.split("/")
        if len(parts)>=3 and parts[1].startswith("Lesson"): lessons[parts[0]+"/"+parts[1]].add("/".join(parts[2:]))
    std=None
    for k,v in lessons.items():
        if std is None: std=v
    mr["lesson_gaps"]={}
    ref=set(); 
    for rel in report[m1]["files"]:
        parts=rel.split("/")
        if len(parts)>=3 and parts[1].startswith("Lesson"): ref.add("/".join(parts[2:]))
    for k,v in lessons.items():
        miss=sorted(ref-v); extra=sorted(v-ref)
        if miss or extra: mr["lesson_gaps"][k]={"missing":miss,"extra":extra}
    mr["blank"]= {r:d["blank_pages"] for r,d in mr["files"].items() if d.get("blank_pages")}
    mr["errors"]= {r:d["error"] for r,d in mr["files"].items() if d.get("error")}
    mr["flags"]= {r:d["flag_words"] for r,d in mr["files"].items() if d.get("flag_words")}
    mr["sizes"]= dict(collections.Counter(str(d.get("sizes")) for d in mr["files"].values() if "sizes" in d))
    fc=collections.Counter()
    for d in mr["files"].values():
        for f,n in d.get("fonts",{}).items(): fc[f]+=n
    mr["fonts"]=dict(fc.most_common(8))
    mr["pdf_pages_total"]=sum(d.get("pages",0) for d in mr["files"].values())
    mr["slides_total"]=sum(d.get("slides",0) for d in mr["files"].values())
for mr in report.values():
    for d in mr["files"].values(): d.pop("_text",None)
OUTDIR.mkdir(exist_ok=True)
(OUTDIR/"qa.json").write_text(json.dumps(report,indent=1))
summary={mn:{k:v for k,v in mr.items() if k!="files"} for mn,mr in report.items()}
(OUTDIR/"qa_summary.json").write_text(json.dumps(summary,indent=1))
print("ok")
