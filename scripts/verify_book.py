"""Check the converted book against its outline and equation numbers.

``myst-tools structure`` checks references, footnotes, images and leftovers.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTENT_DIRS = ("chapters", "front", "back")

def content_files() -> list[Path]:
    return [p for d in CONTENT_DIRS for p in sorted((ROOT / d).glob("*.md"))]


def check_structure(errors: list[str]) -> None:
    outline = json.loads((ROOT / "outline.json").read_text(encoding="utf-8"))

    for ch in outline["chapters"]:
        path = ROOT / "chapters" / f"{ch['slug']}.md"
        if not path.exists():
            errors.append(f"missing chapter file: {path.name}")
            continue
        text = path.read_text(encoding="utf-8")
        if len(text) < 200:
            errors.append(f"chapter too short: {path.name}")
        if "{admonition} Chapter Checklist" not in text:
            errors.append(f"{path.name}: missing Chapter Checklist admonition")
        if not re.search(r"^## Problems\s*$", text, re.M):
            errors.append(f"{path.name}: missing ## Problems heading")
        for sec in ch["sections"]:
            title = sec["title"]
            if re.search(r"Checklist|Problems?", title, re.I):
                continue
            wanted = f"## {title}"
            alt = f"## {title.replace('\\(', '$').replace('\\)', '$')}"
            if wanted not in text and alt not in text:
                errors.append(f"{path.name}: missing section {title!r}")

    myst = ROOT / "myst.yml"
    if not myst.exists():
        errors.append("missing myst.yml")
    else:
        yml = myst.read_text(encoding="utf-8")
        for ch in outline["chapters"]:
            if ch["slug"] not in yml:
                errors.append(f"myst.yml missing toc entry for {ch['slug']}")
        if "equation: false" not in yml:
            errors.append(
                "myst.yml must disable equation auto-numbering; the book "
                "carries its own numbers as \\tag{}"
            )


def check_equation_cites(errors: list[str]) -> None:
    """Prose ``[N.M](#eq-…)`` must match the target label, and a
    'Putting A, B and C together' cluster must name the three preceding tags.
    """
    link_re = re.compile(r"\[(\d+\.\d+)\]\(#(eq-[\w-]+)\)")
    putting_re = re.compile(
        r"Putting\s+"
        r"\[(\d+\.\d+)\]\(#eq-[\w-]+\)"
        r",\s*\[(\d+\.\d+)\]\(#eq-[\w-]+\)"
        r"\s+and\s+\[(\d+\.\d+)\]\(#eq-[\w-]+\)"
        r"\s+together",
        re.I,
    )
    math_re = re.compile(r"(?<!\$)\$\$(?!\$)(.+?)(?<!\$)\$\$(?!\$)", re.S)
    tag_re = re.compile(r"\\tag\{(\d+\.\d+)\}")
    inner_envs = (
        "array",
        "matrix",
        "pmatrix",
        "bmatrix",
        "vmatrix",
        "Vmatrix",
        "cases",
    )

    def tags_inside_inner_env(body: str) -> int:
        n = 0
        for env in inner_envs:
            for m in re.finditer(rf"\\begin\{{{env}\}}", body):
                rest = body[m.end() :]
                end = re.search(rf"\\end\{{{env}\}}", rest)
                if end and r"\tag{" in rest[: end.start()]:
                    n += 1
        return n

    for path in content_files():
        text = path.read_text(encoding="utf-8")
        for num, label in link_re.findall(text):
            want = "eq-" + num.replace(".", "-")
            if label != want:
                errors.append(
                    f"{path.name}: cite [{num}] points at #{label}, "
                    f"expected #{want}"
                )
        inner = sum(tags_inside_inner_env(b) for b in math_re.findall(text))
        if inner:
            errors.append(
                f"{path.name}: {inner} × \\tag inside array/matrix/cases"
            )

        last_tags: list[str] = []
        pos = 0
        for m in math_re.finditer(text):
            prose = text[pos : m.start()]
            pm = putting_re.search(prose)
            if pm and len(last_tags) >= 3:
                cited = [pm.group(1), pm.group(2), pm.group(3)]
                prev = last_tags[-3:]
                if cited != prev:
                    errors.append(
                        f"{path.name}: 'Putting {', '.join(cited)} together' "
                        f"but the three preceding tags are {', '.join(prev)}"
                    )
            tm = tag_re.search(m.group(1))
            if tm:
                last_tags.append(tm.group(1))
            pos = m.end()
        prose = text[pos:]
        pm = putting_re.search(prose)
        if pm and len(last_tags) >= 3:
            cited = [pm.group(1), pm.group(2), pm.group(3)]
            prev = last_tags[-3:]
            if cited != prev:
                errors.append(
                    f"{path.name}: 'Putting {', '.join(cited)} together' "
                    f"but the three preceding tags are {', '.join(prev)}"
                )


def main() -> int:
    errors: list[str] = []
    check_structure(errors)
    check_equation_cites(errors)

    if errors:
        print("VERIFY FAILED")
        for e in errors[:50]:
            print(" -", e)
        if len(errors) > 50:
            print(f" ... and {len(errors) - 50} more")
        return 1

    n_ch = len(json.loads((ROOT / "outline.json").read_text())["chapters"])
    n_img = len(list((ROOT / "images").glob("*")))
    n_eq = sum(
        len(re.findall(r"\\label\{", p.read_text(encoding="utf-8")))
        for p in content_files()
    )
    n_fig = sum(
        len(re.findall(r"^:label: fig-", p.read_text(encoding="utf-8"), re.M))
        for p in content_files()
    )
    print(
        f"OK: {n_ch} chapters, {n_eq} labelled equations, {n_fig} numbered "
        f"figures, {n_img} images, myst.yml present"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
