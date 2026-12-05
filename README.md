# Curriculum Pack Pipeline

Tools that turn a folder of print-ready course materials (PDF lessons, keys, and slide decks) into marketplace-ready products. They run QA across every file, package each module as a zip, write listing copy from real file counts, render cover and preview thumbnails, and build a watermarked preview PDF.

It was designed so two AI agents can run it together: a **content agent** fixes and checks lessons, and a **store agent** packages and lists them. They coordinate only through files in a shared `desk/` folder (see [docs/agent-workflow.md](docs/agent-workflow.md)).

## What it does

| Tool | Purpose |
|------|---------|
| `store.py package` | Zip each module (refusing nested zips) and write listing text and prices |
| `store.py apply / review / ready / status` | The file-based handoff between the two agents |
| `tools/qa.py` | Find blank pages and flagged words, check that Versions A-D match (pages, item counts, text similarity), pair student pages with keys, and compare each module's structure with module 1 |
| `tools/build_listings.py` | Build per-module `listing.md` (title kept under 80 characters, descriptions and "what's included" counted from the files), 1000×1000 cover and sample thumbnails, a watermarked `preview.pdf`, and a bundle listing |
| `tools/typo_scan.py` | Regex typo scan across every PDF |
| `tools/zipcheck.py` | Final check on built zips |
| `tools/desk_viewer.py` | Small local web page showing the feedback log and pending notes |
| `tools/make_sample_course.py` | Generates a tiny placeholder course so everything runs out of the box |

## Quick start

```bash
pip install pymupdf pillow
python tools/make_sample_course.py      # placeholder content only
python tools/qa.py                      # -> review/qa_summary.json
python store.py package                 # -> out/zips, out/listings/*.txt
python tools/build_listings.py          # -> out/listings/<sku>/listing.md, thumbs, preview.pdf
python store.py status
```

## Use your own course

Copy `course.example.json` to `course.json` and `prices.example.json` to `prices.json` (both are git-ignored). Then set the course folder, module SKUs, folder names, titles, store name, disclaimer, keywords, and the words QA should flag. The expected folder layout is what `tools/make_sample_course.py` generates:

```
<course_dir>/
  How to Use This Pack.pdf
  Module 1 - <Name>/
    Module 1 Launch.pdf
    Topic 1 - <Name>/
      Lesson 1 - <Name>/  1 Warm-up.pdf, 2 Guided Notes.pdf, 4 Required Activity.pdf, 5 Assignment.pdf, 6 Exit Ticket.pdf, Keys/
      Extras/Basic Notes/
      Assessments/<Skills Practice - After Lesson N | Quiz | Practice Test>/Version A-D.pdf, Keys/
```

No course content is included in this repository; the sample course is generated placeholder text.

## License

MIT
