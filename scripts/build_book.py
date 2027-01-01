"""Assemble MyST Markdown from cached LibreTexts HTML."""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import BUILD, ROOT
from libretexts_sections import (
    convert_section, download_images, front_matter, load_outline, quick_review, write_back, write_front,
)


def write_chapter(ch: dict, image_map: dict) -> list:
    num = ch["number"]
    title = f"{num}. {ch['title']}"
    label = ch["slug"]
    # A MyST target labels what *follows* it, so it has to precede the H1.
    parts = [
        front_matter(title, f"Chapter {title}", label),
        f"(ch-{num})=\n",
        f"# {title}\n",
    ]
    pending: list = []
    for sec in ch["sections"]:
        # Exercises / Summary as H2 like other sections
        text, pend = convert_section(
            sec, chapter_num=str(num), image_map=image_map, heading_level=2
        )
        parts.append(text)
        pending.extend(pend)
    out = Path(ROOT) / "chapters" / f"{label}.md"
    out.write_text("\n".join(parts).rstrip() + "\n", encoding="utf-8")
    print(f"wrote {out.relative_to(ROOT)} ({len(ch['sections'])} sections)")
    return pending


def write_index(outline: dict) -> None:
    book = outline["book"]
    text = f"""---
title: {book['title']}
---

# {book['title']}

by [Howard Georgi]({book['source_url']}) (Harvard University).

This MyST edition is a web-native conversion of the structured
[LibreTexts]({book['libretexts_url']}) edition of Georgi's open textbook
on vibrations and waves.

## Start reading

Read the [Preface](front/preface.md) or begin with
[Harmonic Oscillation](chapters/ch-01-harmonic-oscillation.md).
Use the chapter checklist to review the main ideas before trying the problems.

{quick_review(Path(ROOT, "index.md"))}## Downloadable editions

<!-- export-downloads:start -->
The published site lists the available PDF and Word editions here, with their
export dates and source revisions. The website may contain more recent changes.
<!-- export-downloads:end -->

## Source and license

© Howard Georgi. Originally published by Prentice Hall (1993); rights returned
to the author for the online edition.
Licensed [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/).

Suggested citation: Georgi, H. *The Physics of Waves*. Harvard University.
LibreTexts edition.

## Table of contents

:::{{toc}}
:context: project
:::
"""
    Path(ROOT, "index.md").write_text(text, encoding="utf-8")


def write_myst_yml(outline: dict) -> None:
    book = outline["book"]
    lines = [
        "version: 1",
        "# Shared navigation, theme and link rules. Run npm ci first.",
        "extends: node_modules/@quadriviumpress/myst-tools/myst.base.yml",
        "project:",
        "  id: physics-of-waves",
        f"  title: {book['title']}",
        "  short_title: Physics of Waves",
        "  description: >-",
        "    A web-native MyST edition of Howard Georgi's open textbook on",
        "    vibrations and waves.",
        "  authors:",
        "    - name: Howard Georgi",
        "      affiliations:",
        "        - institution: Harvard University",
        "  license:",
        "    content: CC-BY-NC-SA-4.0",
        "  open_access: true",
        "  github: QuadriviumPress/physicsOfWaves",
        "  thumbnail: images/social-card.png",
        "  subject: Physics",
        "  # Bindery media configuration",
        "  plugins:",
        "    - node_modules/@quadriviumpress/myst-media/export.mjs",
        "  # End Bindery media configuration",
        "  keywords:",
        "    - waves",
        "    - vibrations",
        "    - oscillations",
        "    - acoustics",
        "    - Fourier analysis",
        "  numbering:",
        "    heading_2: false",
        "    heading_3: false",
        # The book numbers its own equations; those numbers are carried through
        # as \tag{}. Auto-numbering would renumber every display equation from
        # 1 per page — including the ones marked \notag.
        "    equation: false",
        "    exercise:",
        "      enabled: true",
        "      template: Problem %s",
        "  error_rules:",
        "    - id: static-action-file-copied",
        "      severity: warn",
        "    - rule: link-resolves",
        "      severity: ignore",
        "      keys:",
        '        - "{http,https}://**"',
        "    - rule: doi-link-valid",
        "      severity: ignore",
        "  downloads:",
        "    - file: exports/physics-of-waves.pdf",
        "      title: Download the book (PDF)",
        "      static: true",
        "    - file: exports/physics-of-waves.docx",
        "      title: Download the book (Word)",
        "      static: true",
        "  exports:",
        "    - id: book",
        "      format: pdf+tex",
        "      template: ./templates/book",
        "      output: exports/physics-of-waves.pdf",
        "      articles:",
    ]
    front_dir = Path(ROOT) / "front"
    if front_dir.is_dir():
        for path in sorted(front_dir.glob("*.md")):
            lines.append(f"        - file: front/{path.name}")
            lines.append("          level: 0")
    for ch in outline["chapters"]:
        lines.append(f"        - file: chapters/{ch['slug']}.md")
        lines.append("          level: 0")
    back_dir = Path(ROOT) / "back"
    if back_dir.is_dir() and any(back_dir.glob("*.md")):
        lines.append('        - title: "Closing"')
        lines.append("          level: -1")
        for path in sorted(back_dir.glob("*.md")):
            lines.append(f"        - file: back/{path.name}")
            lines.append("          level: 0")
    lines += [
        "  abbreviations:",
        "    SI: International System of Units",
        "  toc:",
        "    - file: index.md",
    ]
    # Include all generated front-matter files (sorted for stable TOC).
    front_dir = Path(ROOT) / "front"
    if front_dir.is_dir():
        for path in sorted(front_dir.glob("*.md")):
            lines.append(f"    - file: front/{path.name}")
    for ch in outline["chapters"]:
        lines.append(f"    - file: chapters/{ch['slug']}.md")
    back_dir = Path(ROOT) / "back"
    if back_dir.is_dir():
        back_files = sorted(back_dir.glob("*.md"))
        if back_files:
            lines.append("    - title: Closing")
            lines.append("      children:")
            for path in back_files:
                lines.append(f"        - file: back/{path.name}")
    lines += [
        "    - file: SOURCES.md",
        "      searchable: false",
        "site:",
        f"  title: {book['title']}",
        "  options:",
        "    outline_maxdepth: 2",
        "    favicon: images/favicon.svg",
        "    style: css/custom.css",
        "    logo: images/logo.svg",
        "    logo_dark: images/logo-dark.svg",
        "    logo_alt: Sine wave crest over a green field",
        "    logo_text: Physics of Waves",
        "  actions:",
        "    - title: LibreTexts edition",
        f"      url: {book['source_url']}",
        "  nav:",
        "    - title: Book catalogue",
        "      url: https://quadriviumpress.github.io/",
        "    - title: Sources & Attribution",
        "      url: /sources",
        "    - title: Contribute",
        "      url: https://github.com/QuadriviumPress/physicsOfWaves/issues/new?labels=correction",
        "",
    ]
    Path(ROOT, "myst.yml").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    outline = load_outline()
    image_map: dict[str, str] = {}
    pending: list = []
    pending.extend(write_front(outline.get("front") or [], image_map))
    for ch in outline["chapters"]:
        pending.extend(write_chapter(ch, image_map))
    pending.extend(write_back(outline.get("back") or [], image_map))
    download_images(pending)
    write_index(outline)
    write_myst_yml(outline)
    # persist image map for reruns
    Path(BUILD).mkdir(parents=True, exist_ok=True)
    Path(BUILD, "image_map.json").write_text(
        json.dumps(image_map, indent=2), encoding="utf-8"
    )
    print(f"Done. {len(image_map)} images mapped.")


if __name__ == "__main__":
    main()
