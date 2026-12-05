import pymupdf as fitz, json, re, zipfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import os, sys as _sys
_sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from course import BUNDLE, COURSE, DISCLAIMER, GRADES, KEYWORDS, MODULES, OUT, PRICES as PRICES_PATH, STORE_NAME, SUBJECT
L = OUT/"listings"
PRICES = json.loads(PRICES_PATH.read_text())
FD = Path(os.environ.get("FONT_DIR", r"C:\Windows\Fonts"))
def font(sz, bold=False):
    for n in (["calibrib.ttf","arialbd.ttf"] if bold else ["calibri.ttf","arial.ttf"]):
        if (FD/n).exists(): return ImageFont.truetype(str(FD/n), sz)
    return ImageFont.load_default()
NAVY=(29,46,84); TEAL=(47,120,110); CREAM=(250,247,238); YEL=(253,240,190)
MODS = list(MODULES)
def inventory(m):
    files=[p for p in m.rglob("*") if p.is_file()]
    rel=[p.relative_to(m).as_posix() for p in files]
    pdfs=[p for p in files if p.suffix.lower()==".pdf"]
    inv={}
    topics=[]
    for t in sorted(m.glob("Topic * - *")):
        lessons=[l.name for l in sorted(t.glob("Lesson * - *"),key=lambda x:int(re.search(r"Lesson (\d+)",x.name).group(1)))]
        # page-1 title of guided notes for display name
        names=[]
        for l in lessons:
            g=fitz.open(t/l/"2 Guided Notes.pdf")[0].get_text().splitlines()
            ln=[x for x in g if "Lesson" in x and ":" in x]
            names.append(ln[0].split(":",1)[1].strip() if ln else l.split(" - ",1)[1])
        topics.append((t.name, names))
    c=lambda pat: sum(1 for r in rel if re.search(pat,r))
    inv["topics"]=topics
    inv["lessons"]=sum(len(n) for _,n in topics)
    inv["slides_files"]=c(r"\.pptx$")
    inv["slides"]=sum(len([x for x in zipfile.ZipFile(p).namelist() if re.match(r"ppt/slides/slide\d+\.xml$",x)]) for p in files if p.suffix==".pptx")
    inv["pdfs"]=len(pdfs); inv["pages"]=sum(fitz.open(p).page_count for p in pdfs)
    inv["keys"]=c(r"/Keys/.*\.pdf$")
    inv["skills_sets"]=len({r.split("/Version")[0] for r in rel if "Skills Practice - After" in r and "Keys" not in r})
    inv["quizzes"]=len({r.split("/Version")[0] for r in rel if "/Quiz/" in r and "Keys" not in r})
    inv["ptests"]=len({r.split("/Version")[0] for r in rel if "/Practice Test/" in r and "Keys" not in r})
    inv["basic"]=c(r"Basic Notes/Lesson .*(?<!Key)\.pdf$")
    inv["indep"]=c(r"Independent Learning/Lesson .*(?<!Key)\.pdf$")
    inv["sub"]=c(r"Sub Lesson/Topic \d+ Sub Lesson\.pdf$")
    inv["vocab"]=c(r"/Vocabulary\.pdf$"); inv["wordwall"]=c(r"/Word Wall\.pdf$"); inv["study"]=c(r"/Study Sheet\.pdf$"); inv["objectives"]=c(r"/Lesson Objectives\.pdf$")
    inv["files"]=len(files)
    return inv
def listing(sku,n,folder,ztitle,phrase,inv,price):
    title=f"{SUBJECT} Module {n}: {phrase} | Notes, Quizzes, Tests"
    if len(title)>80: title=f"{SUBJECT} Module {n}: {phrase} | Notes & Tests"
    if len(title)>80: title=f"{SUBJECT} Module {n}: {phrase}"
    assert len(title)<=80, title
    tl="\n".join(f"- **{t.split(' - ',1)[1]}** ({t.split(' - ')[0]}): " + "; ".join(f"L{i+1} {x}" for i,x in enumerate(nm)) for t,nm in inv["topics"])
    L_=inv["lessons"]; T=len(inv["topics"])
    short=(f"A print-ready {SUBJECT} unit: {L_} lessons across {T} topics with guided notes, warm-ups, activities, homework, exit tickets, PowerPoint slides, "
           f"Basic Notes, skills practice, quizzes, and practice tests in Versions A-D, all with answer keys.")
    full=f"""Teach {folder.split(' - ',1)[1]} from start to finish with a ready-to-print lesson set for {SUBJECT}. Every lesson follows the same routine: warm-up, guided notes, required activity, assignment, and exit ticket, with matching PowerPoint slides and a key for each page.

**Lessons in this module**
{tl}

**Built for differentiation and reteaching**
- Basic Notes walk the same ideas with more steps and an easier start (one set per lesson).
- Independent Learning packets let a student work through a lesson without the lecture (one per lesson).
- A Sub Lesson per topic for a day you are out.

**Versions A, B, C, and D**
Skills practice, quizzes, and practice tests each come in Versions A, B, C, and D. The four versions are the same items in the same order with new numbers, so you can use them for retakes, rows, or spiral review, and every version has its own key.

**Format**
- The download is a zip of print PDFs plus PowerPoint (.pptx) slides.
- It is not an editable test file, and it has no video.
- Start with "How to Use This Pack.pdf" at the top of the zip.

**Please note**
{DISCLAIMER}
"""
    inc=f"""- {L_} lessons, each with: Warm-up, Guided Notes, Required Activity, Assignment (homework), Exit Ticket, and PowerPoint slides ({inv['slides_files']} slide decks, {inv['slides']} slides total)
- {inv['basic']} Basic Notes (one per lesson) and {inv['indep']} Independent Learning packets
- {inv['skills_sets']} Skills Practice sets, {inv['quizzes']} quizzes, and {inv['ptests']} practice tests, each in Versions A, B, C, D
- Per topic: Vocabulary, Word Wall, Study Sheet, Lesson Objectives, and a Sub Lesson (student + teacher pages) — {T} topics
- Teacher pages: Module Launch, Timeline (pacing), Standards Crosswalk, Data Tracker, Parent Letter, and How to Use This Pack
- {inv['keys']} answer keys in Keys folders
- Totals: {inv['pdfs']} print PDFs ({inv['pages']} pages) + {inv['slides_files']} PowerPoint files; {inv['files']} files in the module folder"""
    kw=f"{phrase.lower().replace('&','and')}, {KEYWORDS}"
    md=f"""# {sku} — listing
SKU: {sku}
Price: ${price}
File to upload: out/zips/{ztitle}.zip
Upload only after the content agent marks this module ready.

## Title ({len(title)} chars)
{title}

## Short description
{short}

## Full description
{full}
## What's included (counted from the files)
{inc}

## Grade levels
{GRADES}

## Marketplace subject and resource-type tags
- Subject: Math > {SUBJECT}
- Resource types: Lessons, Guided Notes, Assessments, Homework, Worksheets, PowerPoint Presentations, Unit Plans, Activities
- Format: PDF, PowerPoint (in a Zip)

## Keywords
{kw}

## Preview and thumbnails
- Preview PDF: listings/{sku}/preview.pdf (How to Use, one Guided Notes page, one Basic Notes page, one Skills Practice page, one small key; no practice test key)
- Thumbnails: listings/{sku}/thumbs/1_cover.png … 4_skills.png (1000x1000)
"""
    return title,md
def watermark(page):
    r=page.rect
    p0=fitz.Point((r.width-385)/2,(r.height+270)/2)
    page.insert_text(p0, "PREVIEW", fontsize=110, fontname="helv",
        color=(0.85,0.2,0.2), fill_opacity=0.18, stroke_opacity=0.18, morph=(p0, fitz.Matrix(35)), overlay=True)
def render(doc,i,w=900):
    pg=doc[i]; z=w/pg.rect.width; pix=pg.get_pixmap(matrix=fitz.Matrix(z,z))
    return Image.frombytes("RGB",(pix.width,pix.height),pix.samples)
def wrap(d,text,f,maxw):
    words=text.split(); lines=[]; cur=""
    for w in words:
        t=(cur+" "+w).strip()
        if d.textlength(t,font=f)<=maxw: cur=t
        else: lines.append(cur); cur=w
    if cur: lines.append(cur)
    return lines
def cover(n,phrase,inv,path):
    im=Image.new("RGB",(1000,1000),CREAM); d=ImageDraw.Draw(im)
    d.rectangle([0,0,1000,250],fill=NAVY); d.rectangle([0,250,1000,262],fill=TEAL)
    d.text((60,45),SUBJECT.upper(),font=font(44,True),fill=(255,255,255))
    d.text((60,105),f"Module {n}",font=font(96,True),fill=(255,255,255))
    y=300
    for ln in wrap(d,phrase,font(64,True),880): d.text((60,y),ln,font=font(64,True),fill=NAVY); y+=74
    y+=14
    nl=inv["lessons"]; nt=len(inv["topics"])
    lh=min(30,int((800-y)/(nl+nt*1.35+0.3))); th=int(lh*1.3)
    for t,nm in inv["topics"]:
        d.text((60,y),t.split(" - ",1)[1],font=font(int(th*0.8),True),fill=TEAL); y+=th
        for x in nm:
            d.text((80,y),"• "+x,font=font(int(lh*0.85)),fill=(40,40,40)); y+=lh
        y+=int(lh*0.05)
    d.rectangle([0,820,1000,1000],fill=YEL)
    d.text((60,840),f"{inv['lessons']} lessons • Guided + Basic Notes • Slides",font=font(36,True),fill=NAVY)
    d.text((60,888),"Quizzes & Practice Tests in Versions A–D • Keys",font=font(36,True),fill=NAVY)
    d.text((60,940),"Print PDF + PowerPoint",font=font(30),fill=(60,60,60))
    d.text((800,945),STORE_NAME,font=font(32,True),fill=TEAL)
    im.save(path)
def sample(img,label,n,path):
    im=Image.new("RGB",(1000,1000),CREAM); d=ImageDraw.Draw(im)
    d.rectangle([0,0,1000,90],fill=NAVY)
    d.text((40,22),f"{SUBJECT} Module {n} • {label}",font=font(40,True),fill=(255,255,255))
    h=880; w=int(img.width*h/img.height); img=img.resize((w,h),Image.LANCZOS)
    x=(1000-w)//2; d.rectangle([x-3,103,x+w+2,103+h+2],fill=(180,180,180)); im.paste(img,(x,105))
    ov=Image.new("RGBA",(1000,1000),(0,0,0,0)); od=ImageDraw.Draw(ov)
    tx=Image.new("RGBA",(900,200),(0,0,0,0)); ImageDraw.Draw(tx).text((40,20),"PREVIEW",font=font(150,True),fill=(200,40,40,60))
    tx=tx.rotate(35,expand=True); ov.paste(tx,((1000-tx.width)//2,(1000-tx.height)//2+50),tx)
    im=Image.alpha_composite(im.convert("RGBA"),ov).convert("RGB"); im.save(path)
report={}
howto=COURSE/"How to Use This Pack.pdf"
for sku,n,folder,ztitle,phrase in MODS:
    m=COURSE/folder; inv=inventory(m); d=L/sku; (d/"thumbs").mkdir(parents=True,exist_ok=True)
    title,md=listing(sku,n,folder,ztitle,phrase,inv,PRICES["modules"][sku]); (d/"listing.md").write_text(md,encoding="utf-8")
    t1=sorted(m.glob("Topic 1 - *"))[0]; l1=sorted(t1.glob("Lesson 1 - *"))[0]
    gn=l1/"2 Guided Notes.pdf"; bn=sorted((t1/"Extras"/"Basic Notes").glob("Lesson 1 - *.pdf"))[0]
    sk=t1/"Assessments"/"Skills Practice - After Lesson 1"/"Version A.pdf"; key=l1/"Keys"/"6 Exit Ticket Key.pdf"
    src=[(howto,None),(gn,0),(bn,0),(sk,0),(key,0)]
    pv=fitz.open()
    for p,pg in src:
        s=fitz.open(p)
        if pg is None: pv.insert_pdf(s)
        else: pv.insert_pdf(s,from_page=pg,to_page=pg)
    for page in pv: watermark(page)
    pv.save(d/"preview.pdf",garbage=3,deflate=True)
    cover(n,phrase,inv,d/"thumbs"/"1_cover.png")
    sample(render(fitz.open(gn),0),"Guided Notes",n,d/"thumbs"/"2_guided_notes.png")
    sample(render(fitz.open(bn),0),"Basic Notes",n,d/"thumbs"/"3_basic_notes.png")
    sample(render(fitz.open(sk),0),"Skills Practice (A–D)",n,d/"thumbs"/"4_skills.png")
    report[sku]={"title":title,"len":len(title),"inv":{k:v for k,v in inv.items() if k!="topics"},"preview_pages":pv.page_count,"preview_src":[str(p.relative_to(COURSE)) for p,_ in src]}
    report[sku]["_inv"]=inv
# bundle
d=L/BUNDLE["sku"]; (d/"thumbs").mkdir(parents=True,exist_ok=True)
im=Image.new("RGB",(1000,1000),CREAM); dr=ImageDraw.Draw(im)
dr.rectangle([0,0,1000,300],fill=NAVY); dr.rectangle([0,300,1000,312],fill=TEAL)
dr.text((60,50),SUBJECT.upper(),font=font(50,True),fill=(255,255,255)); dr.text((60,115),"Full Year Bundle",font=font(100,True),fill=(255,255,255))
y=350
for sku,n,folder,ztitle,phrase in MODS:
    dr.rounded_rectangle([60,y,940,y+82],radius=14,fill=(255,255,255),outline=NAVY,width=3)
    dr.text((85,y+10),f"Module {n}",font=font(30,True),fill=TEAL); dr.text((85,y+42),phrase,font=font(30,True),fill=NAVY); y+=94
dr.rectangle([0,840,1000,1000],fill=YEL)
tl=sum(report[s]["inv"]["lessons"] for s,*_ in MODS)
dr.text((60,860),f"{len(MODS)} modules • {tl} lessons • Notes, Slides, Quizzes, Tests",font=font(36,True),fill=NAVY)
dr.text((60,910),"Versions A–D with keys • Print PDF + PowerPoint",font=font(34),fill=NAVY)
dr.text((800,950),STORE_NAME,font=font(32,True),fill=TEAL)
im.save(d/"thumbs"/"1_cover.png")
# bundle contents tile: 5 module covers
tile=Image.new("RGB",(1000,1000),CREAM); td=ImageDraw.Draw(tile)
td.rectangle([0,0,1000,90],fill=NAVY); td.text((40,22),f"{SUBJECT} • What's inside",font=font(40,True),fill=(255,255,255))
pos=[(40,120),(360,120),(680,120),(200,450),(520,450),(40,450),(680,450)]
for (sku,*_),(x,y) in zip(MODS,pos):
    c=Image.open(L/sku/"thumbs"/"1_cover.png").resize((280,280)); tile.paste(c,(x,y))
td.text((60,800),f"{sum(report[s]['inv']['pdfs'] for s,*_ in MODS)} print PDFs • {sum(report[s]['inv']['slides_files'] for s,*_ in MODS)} PowerPoint decks",font=font(38,True),fill=NAVY)
td.text((60,860),f"{len(MODS)} separate downloads, one per module",font=font(34),fill=(60,60,60))
tile.save(d/"thumbs"/"2_whats_inside.png")
total=sum(PRICES["modules"].values())
btitle=BUNDLE["title"][:80]
assert len(btitle)<=80
mods="\n".join(f"- Module {n}: {folder.split(' - ',1)[1]} — {report[sku]['inv']['lessons']} lessons (${PRICES['modules'][sku]})" for sku,n,folder,_,_ in MODS)
bmd=f"""# {BUNDLE['sku']} — bundle listing
SKU: {BUNDLE['sku']}
Price: ${PRICES['bundle']} (the {len(MODS)} modules separately: ${total}; buyer saves ${total-PRICES['bundle']}, {round(100*(total-PRICES['bundle'])/total)}%)
Upload: NONE. On the marketplace, create a bundle made of the module listings. Do not upload another zip.
Create this only after every module listing is live.

## Title ({len(btitle)} chars)
{btitle}

## Short description
A full year of {SUBJECT} in {len(MODS)} modules: {tl} lessons with guided notes, Basic Notes, warm-ups, activities, homework, exit tickets, PowerPoint slides, and skills practice, quizzes, and practice tests in Versions A-D with keys.

## Full description
Get every {STORE_NAME} {SUBJECT} module in one bundle and save ${total-PRICES['bundle']} compared with buying them one at a time.

**Included modules (each is its own download)**
{mods}

Every lesson follows the same routine: warm-up, guided notes, required activity, assignment, and exit ticket, with PowerPoint slides and keys. Each topic adds vocabulary, a word wall, a study sheet, lesson objectives, Basic Notes, Independent Learning packets, and a sub lesson.

**Versions A, B, C, and D**
Skills practice, quizzes, and practice tests come in Versions A, B, C, and D: the same items in the same order with new numbers, each with its own key.

**Format**
Print PDF plus PowerPoint (.pptx) in zip files. Not an editable test file. No video.

**Please note**
{DISCLAIMER}

## What's included (counted from the files)
- {tl} lessons across {sum(len(report[s]['_inv']['topics']) for s,*_ in MODS)} topics in {len(MODS)} modules
- {sum(report[s]['inv']['pdfs'] for s,*_ in MODS)} print PDFs ({sum(report[s]['inv']['pages'] for s,*_ in MODS)} pages) and {sum(report[s]['inv']['slides_files'] for s,*_ in MODS)} PowerPoint decks ({sum(report[s]['inv']['slides'] for s,*_ in MODS)} slides)
- {sum(report[s]['inv']['keys'] for s,*_ in MODS)} answer keys

## Grade levels
{GRADES}

## Marketplace subject and resource-type tags
- Subject: Math > {SUBJECT}
- Resource types: Bundle, Lessons, Guided Notes, Assessments, Homework, PowerPoint Presentations, Unit Plans
- Format: Bundle of {len(MODS)} resources (each PDF + PowerPoint in a Zip)

## Keywords
{KEYWORDS}

## Thumbnails
- listings/{BUNDLE['sku']}/thumbs/1_cover.png, 2_whats_inside.png (1000x1000)
"""
(d/"listing.md").write_text(bmd,encoding="utf-8")
for r in report.values(): r.pop("_inv",None)
report[BUNDLE["sku"]]={"title":btitle,"len":len(btitle)}
(L/"_build_report.json").write_text(json.dumps(report,indent=1))
print(json.dumps(report,indent=1))
