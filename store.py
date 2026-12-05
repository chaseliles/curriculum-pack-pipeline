"""Store desk for a curriculum pack.

Packages course modules into zips, writes listing text and prices, and passes
customer reviews to the content agent through a shared "desk" folder. It never
logs in to a marketplace or uploads anything.
"""

from __future__ import annotations

import argparse
import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from course import BUNDLE, COURSE, DESK, DISCLAIMER, MODULES, OUT, PRICES, STORE_NAME, SUBJECT

FOR_GROK = DESK / "for-grok"
FOR_STORE = DESK / "for-store"
DONE = DESK / "done"


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")


def load_prices() -> dict:
    return json.loads(PRICES.read_text(encoding="utf-8"))


def save_prices(data: dict) -> None:
    PRICES.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def module_by_sku(sku: str) -> tuple:
    for row in MODULES:
        if row[0] == sku or str(row[1]) == sku:
            return row
    raise SystemExit(f"unknown module {sku}")


def listing_text(sku: str, folder: str, title: str, price: int) -> str:
    return f"""Store: {STORE_NAME}
SKU: {sku}
Price: ${price}
File to upload: {title}.zip
Product type: Digital download

Title
{title}

Description
Print-ready {SUBJECT} lessons: notes, practice, quizzes, and practice tests. Teach the whole lesson, or use the notes, the practice, or a ticket on the day you need it.

The download is a PDF for print, plus PowerPoint slides. It is not an editable test file and it does not include video.

Versions A, B, C, and D of the skills practice, quiz, and practice test are the same items in the same order with new numbers. Keys are in the Keys folders.

{DISCLAIMER}

Preview
Use the How to Use page, one guided notes page, one Basic Notes page, one student skills or quiz page, and one small key. Do not put a practice test key in the preview.

Folder inside the zip
How to Use This Pack.pdf
{folder}
"""


def package_one(sku: str, prices: dict, dry: bool) -> Path | None:
    sku, _n, folder, title, _phrase = module_by_sku(sku)
    src = COURSE / folder
    how = COURSE / "How to Use This Pack.pdf"
    if not src.is_dir():
        raise SystemExit(f"missing {src}")
    if not how.is_file():
        raise SystemExit(f"missing {how}")
    dest_dir = OUT / "zips"
    list_dir = OUT / "listings"
    dest = dest_dir / f"{title}.zip"
    files = [p for p in src.rglob("*") if p.is_file()]
    nested = [p for p in files if p.suffix.lower() == ".zip"]
    if nested:
        raise SystemExit("refusing to ship a zip inside the product: " + str(nested[0]))
    price = int(prices["modules"][sku])
    text = listing_text(sku, folder, title, price)
    print(f"{sku}  ${price}  {len(files)} files  {title}.zip")
    if dry:
        return None
    dest_dir.mkdir(parents=True, exist_ok=True)
    list_dir.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        dest.unlink()
    with zipfile.ZipFile(dest, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.write(how, "How to Use This Pack.pdf")
        for path in files:
            arc = Path(folder) / path.relative_to(src)
            zf.write(path, arc.as_posix())
    (list_dir / f"{sku}.txt").write_text(text, encoding="utf-8")
    print(f"  wrote {dest}")
    return dest


def write_bundle_listing(prices: dict) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "listings").mkdir(parents=True, exist_ok=True)
    lines = [
        f"Store: {STORE_NAME}",
        f"SKU: {BUNDLE['sku']}",
        f"Price: ${prices['bundle']}",
        "Do not upload another zip. On the marketplace, create a bundle",
        "made of the module listings.",
        "",
        "Title",
        BUNDLE["title"],
        "",
        "Includes",
    ]
    for sku, _n, _folder, title, _phrase in MODULES:
        lines.append(f"- {title} (${prices['modules'][sku]})")
    (OUT / "listings" / f"{BUNDLE['sku']}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


def cmd_package(args: argparse.Namespace) -> None:
    prices = load_prices()
    skus = [args.sku] if args.sku else [row[0] for row in MODULES]
    for sku in skus:
        package_one(sku, prices, args.dry_run)
    if not args.dry_run:
        write_bundle_listing(prices)
        print(f"bundle ${prices['bundle']}  listing only, no year zip")


def cmd_review(args: argparse.Namespace) -> None:
    FOR_GROK.mkdir(parents=True, exist_ok=True)
    text = args.text
    if args.file:
        text = Path(args.file).read_text(encoding="utf-8").strip()
    if not text:
        raise SystemExit("a review needs text")
    item = {
        "id": now(),
        "product": args.product,
        "stars": args.stars,
        "text": text,
        "status": "new",
    }
    path = FOR_GROK / f"{item['id']}.json"
    path.write_text(json.dumps(item, indent=2) + "\n", encoding="utf-8")
    print(f"for grok  {path.name}")


def cmd_ready(args: argparse.Namespace) -> None:
    FOR_STORE.mkdir(parents=True, exist_ok=True)
    item = {"id": now(), "action": "ready", "sku": args.sku, "note": args.note or ""}
    path = FOR_STORE / f"{item['id']}.json"
    path.write_text(json.dumps(item, indent=2) + "\n", encoding="utf-8")
    print(f"for store  {path.name}")


def cmd_apply(_args: argparse.Namespace) -> None:
    FOR_STORE.mkdir(parents=True, exist_ok=True)
    DONE.mkdir(parents=True, exist_ok=True)
    orders = sorted(FOR_STORE.glob("*.json"))
    if not orders:
        print("no notes from grok")
        return
    prices = load_prices()
    for path in orders:
        order = json.loads(path.read_text(encoding="utf-8"))
        action = order.get("action")
        if action == "ready":
            sku = order.get("sku", "all")
            skus = [row[0] for row in MODULES] if sku == "all" else [sku]
            for one in skus:
                package_one(one, prices, dry=False)
            write_bundle_listing(prices)
        elif action == "set-price":
            sku = order["sku"]
            if sku == BUNDLE["sku"]:
                prices["bundle"] = int(order["price"])
            else:
                sku = module_by_sku(sku)[0]
                prices["modules"][sku] = int(order["price"])
            save_prices(prices)
            print(f"price {sku} ${order['price']}")
        elif action == "hold":
            print("hold", order.get("note", ""))
        else:
            print("skipped unknown action", action)
        path.replace(DONE / path.name)


def cmd_status(_args: argparse.Namespace) -> None:
    prices = load_prices()
    print(f"store {prices['store']}")
    for sku, _n, _folder, title, _phrase in MODULES:
        zip_path = OUT / "zips" / f"{title}.zip"
        mark = "packaged" if zip_path.exists() else "not packaged"
        print(f"  {sku}  ${prices['modules'][sku]}  {mark}")
    print(f"  {BUNDLE['sku']}  ${prices['bundle']}  bundle listing, no zip")
    reviews = sorted(FOR_GROK.glob("*.json")) if FOR_GROK.exists() else []
    orders = sorted(FOR_STORE.glob("*.json")) if FOR_STORE.exists() else []
    print(f"reviews waiting for grok: {len(reviews)}")
    for path in reviews:
        item = json.loads(path.read_text(encoding="utf-8"))
        print(f"  {path.name}  {item.get('stars')}  {item.get('product')}")
    print(f"notes waiting for the store: {len(orders)}")
    for path in orders:
        item = json.loads(path.read_text(encoding="utf-8"))
        print(f"  {path.name}  {item.get('action')}  {item.get('sku', '')}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Curriculum pack store desk")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("package", help="zip modules and write listing prices")
    p.add_argument("--sku", help="a module SKU from course.json, or omit for all")
    p.add_argument("--dry-run", action="store_true")
    p.set_defaults(func=cmd_package)

    r = sub.add_parser("review", help="file a customer review for grok")
    r.add_argument("--product", required=True)
    r.add_argument("--stars", type=int, choices=(1, 2, 3, 4, 5), required=True)
    r.add_argument("--text", default="")
    r.add_argument("--file")
    r.set_defaults(func=cmd_review)

    y = sub.add_parser("ready", help="tell the store a module is ready to package")
    y.add_argument("--sku", default="all")
    y.add_argument("--note", default="")
    y.set_defaults(func=cmd_ready)

    a = sub.add_parser("apply", help="carry out notes grok left for the store")
    a.set_defaults(func=cmd_apply)

    s = sub.add_parser("status")
    s.set_defaults(func=cmd_status)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
