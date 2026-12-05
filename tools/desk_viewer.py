import http.server, html, json, os, re, datetime
import sys as _sys
from pathlib import Path as _P
_sys.path.insert(0, str(_P(__file__).resolve().parents[1]))
from course import CFG, COURSE, OUT, REVIEW
from course import DESK as _DESK, STORE_NAME
DESK = str(_DESK)
COLORS = {"open":"#e5534b","working":"#f2a20c","done":"#2ea37a","question":"#3b82f6","wontfix":"#8b8f97"}
def items(text):
    out, cur = [], None
    for line in text.splitlines():
        if line.startswith("## "):
            parts = [p.strip() for p in line[3:].split("|")]
            cur = {"id":parts[0], "status":(parts[1].lower() if len(parts)>1 else ""), "sku":(parts[2] if len(parts)>2 else ""), "title":(" | ".join(parts[3:]) if len(parts)>3 else ""), "body":[]}
            out.append(cur)
        elif cur is not None:
            cur["body"].append(line)
    return out
def page():
    p = os.path.join(DESK, "feedback-log.md")
    text = open(p, encoding="utf-8", errors="replace").read() if os.path.exists(p) else ""
    mt = datetime.datetime.fromtimestamp(os.path.getmtime(p)).strftime("%b %d %I:%M %p") if text else "missing"
    its = items(text)
    counts = {}
    for i in its: counts[i["status"]] = counts.get(i["status"],0)+1
    chips = "".join(f'<span class="chip" style="background:{COLORS.get(k,"#555")}">{html.escape(k or "?")} {v}</span>' for k,v in sorted(counts.items()))
    cards = ""
    order = {"question":0,"working":1,"open":2,"done":3,"wontfix":4}
    for i in sorted(its, key=lambda x:(order.get(x["status"],5))):
        c = COLORS.get(i["status"],"#555")
        body = html.escape("\n".join(i["body"]).strip())
        cards += f'<div class="card" style="border-left:6px solid {c}"><div class="h"><b>{html.escape(i["id"])}</b><span class="chip" style="background:{c}">{html.escape(i["status"] or "?")}</span><span class="sku">{html.escape(i["sku"])}</span></div><div class="t">{html.escape(i["title"])}</div><pre>{body}</pre></div>'
    notes = ""
    for sub in ("for-store","for-grok"):
        d = os.path.join(DESK, sub)
        files = sorted(os.listdir(d), key=lambda f: os.path.getmtime(os.path.join(d,f)), reverse=True) if os.path.isdir(d) else []
        rows = ""
        for f in files[:30]:
            fp = os.path.join(d,f)
            if os.path.isfile(fp):
                when = datetime.datetime.fromtimestamp(os.path.getmtime(fp)).strftime("%b %d %I:%M %p")
                try: content = open(fp, encoding="utf-8", errors="replace").read()[:600]
                except Exception: content = ""
                rows += f'<div class="note"><b>{html.escape(f)}</b> <span class="sku">{when}</span><pre>{html.escape(content)}</pre></div>'
        notes += f'<h2>{sub}</h2>' + (rows or '<p class="sku">empty</p>')
    return f'''<!doctype html><html><head><meta charset="utf-8"><meta http-equiv="refresh" content="15"><title>{STORE_NAME} desk</title>
<style>body{{font-family:Segoe UI,sans-serif;background:#f6f7f9;color:#23262d;margin:0;padding:24px;max-width:1100px;margin:auto}}
h1{{margin:0 0 4px}}.chip{{color:#fff;border-radius:12px;padding:2px 10px;font-size:13px;margin-right:6px}}
.card,.note{{background:#fff;border-radius:10px;padding:12px 16px;margin:10px 0;box-shadow:0 1px 3px #0001}}
.h{{display:flex;gap:10px;align-items:center}}.t{{margin:6px 0;font-weight:600}}.sku{{color:#777;font-size:13px}}
pre{{white-space:pre-wrap;font-family:inherit;margin:4px 0 0;color:#444}}.grid{{display:grid;grid-template-columns:2fr 1fr;gap:24px}}</style></head>
<body><h1>{STORE_NAME} desk</h1><p class="sku">Log updated {mt} &middot; page refreshes every 15 seconds</p><p>{chips}</p>
<div class="grid"><div><h2>Feedback log</h2>{cards or "<pre>"+html.escape(text)+"</pre>"}</div><div>{notes}</div></div></body></html>'''
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        b = page().encode("utf-8"); self.send_response(200)
        self.send_header("Content-Type","text/html; charset=utf-8"); self.send_header("Content-Length",str(len(b))); self.end_headers(); self.wfile.write(b)
    def log_message(self,*a): pass
http.server.ThreadingHTTPServer(("127.0.0.1",8765),H).serve_forever()
