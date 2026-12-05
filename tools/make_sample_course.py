"""Generate a tiny placeholder course so every tool can run end to end.

All content is made up ("Sample problem 1: Solve 2x + 3 = 11"). It only
mirrors the folder layout the tools expect. Replace sample-course/ with your
own materials (or point course_dir in course.json at them).
"""
import sys
from pathlib import Path

import pymupdf as fitz

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from course import COURSE, MODULES  # noqa: E402


def pdf(path: Path, title: str, lines: list[str], pages: int = 1) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    doc = fitz.open()
    for p in range(pages):
        page = doc.new_page(width=612, height=792)
        page.insert_text((60, 80), title, fontsize=18)
        y = 120
        for ln in lines:
            page.insert_text((60, y), ln, fontsize=12)
            y += 22
        page.insert_text((60, 760), f"SAMPLE - placeholder content - page {p + 1}", fontsize=9)
    doc.save(path)


def items(n: int, version: str = "A", key: bool = False) -> list[str]:
    out = []
    for i in range(1, n + 1):
        a = i + "ABCD".index(version)
        q = f"{i}. Solve {a}x + 3 = {a * 4 + 3}."
        out.append(q + (f"   x = 4" if key else ""))
    return out


def main() -> None:
    pdf(COURSE / "How to Use This Pack.pdf", "How to Use This Pack", ["Sample teacher guide (placeholder)."])
    for _sku, n, folder, _title, phrase in MODULES:
        m = COURSE / folder
        pdf(m / "How to Use This Pack.pdf", "How to Use This Pack", ["Sample teacher guide (placeholder)."])
        pdf(m / f"Module {n} Launch.pdf", f"Module {n} Launch", [f"{phrase}: sample module overview."])
        topic = m / f"Topic 1 - Sample Topic {n}"
        lesson = topic / "Lesson 1 - Sample Lesson"
        pdf(lesson / "2 Guided Notes.pdf", f"Lesson 1: Sample Lesson {n}", items(3), pages=2)
        pdf(lesson / "Keys" / "2 Guided Notes Key.pdf", f"Lesson 1: Sample Lesson {n} Key", items(3, key=True), pages=2)
        for name in ("1 Warm-up", "4 Required Activity", "5 Assignment", "6 Exit Ticket"):
            pdf(lesson / f"{name}.pdf", name, items(2))
            pdf(lesson / "Keys" / f"{name} Key.pdf", f"{name} Key", items(2, key=True))
        pdf(topic / "Extras" / "Basic Notes" / "Lesson 1 - Sample Lesson.pdf", "Basic Notes", items(2))
        pdf(topic / "Extras" / "Basic Notes" / "Keys" / "Lesson 1 - Sample Lesson Key.pdf", "Basic Notes Key", items(2, key=True))
        for group in ("Skills Practice - After Lesson 1", "Quiz", "Practice Test"):
            for v in "ABCD":
                pdf(topic / "Assessments" / group / f"Version {v}.pdf", f"{group} Version {v}", items(4, v), pages=2)
                pdf(topic / "Assessments" / group / "Keys" / f"Version {v} Key.pdf", f"{group} Version {v} Key", items(4, v, True), pages=2)
    print(f"sample course written to {COURSE}")


if __name__ == "__main__":
    main()
