# Two-agent desk workflow

The pipeline was built to be run by two AI agents (for example, two Grok bots) that never edit each other's files and talk only through JSON and Markdown files in a shared `desk/` folder.

| Role | Owns | Never touches |
|------|------|---------------|
| **Content agent** | The course folder, `desk/feedback-log.md`, `desk/for-store/` | `out/`, prices, `store.py`, packaging |
| **Store agent** | `out/`, `prices.json`, listings, `desk/for-grok/` | Lesson files |

## The feedback log (`desk/feedback-log.md`)

Every item uses one shape, and items are never deleted:

```
## FB-001 | open | sample-m2 | M2 T1 L1 Guided Notes p2
Problem: <one or two lines>
Fix: <what changed, filled in when done>
```

Status is one of `open`, `working`, `done`, `question`, or `wontfix`. Problems the content agent finds itself are logged as `BS-###`. Questions for the store agent are `Q-###` with status `question`; the content agent keeps working on other items while it waits for an answer.

`tools/desk_viewer.py` serves a live, auto-refreshing view of the log and the pending notes.

## Ready notes

When a module passes every check (math, originality, content and alignment, graphics and layout, and keys matching student pages) and has no open items, the content agent writes `desk/for-store/<sku>-ready.json`:

```json
{"action":"ready","sku":"sample-m1","checks":["math","copyright","content","graphics","keys"],"closed":["FB-006","BS-001"],"note":"one line"}
```

It writes a `.tmp` file first and then renames it, so the store agent never reads a half-written file. `{"action":"hold", ...}` pulls a module back, and `{"action":"set-price", ...}` changes a price.

## Store side

```bash
python store.py apply      # act on every note in desk/for-store (package, price, hold)
python store.py review --product sample-m1 --stars 4 --text "..."   # pass a customer review to the content agent
python store.py status
```

## Rules that kept it reliable

- Work through modules in order and don't stop for approval on routine fixes. Re-run checks after every fix.
- Versions A through D must have the same items in the same order with new numbers. `tools/qa.py` checks page counts, item counts, and text similarity.
- Never ship a zip inside a product zip, old drafts, or files from another course. `store.py` and `tools/zipcheck.py` both refuse these.
