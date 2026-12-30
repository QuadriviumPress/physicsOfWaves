"""Edition-specific LibreTexts math, attribution and callout rules."""
import re

FOOTER_AUTHORS = ("Howard Georgi", "Douglas Cline")


def finish_math(tex: str) -> str:
    # Blank lines inside $$…$$ break CommonMark/MyST math fencing, so KaTeX
    # never sees the equation and raw $$ / \begin{array} leak into the HTML.
    tex = re.sub(r"\n\s*\n+", "\n", tex)
    # Bare sin/cos/tan render as italic variables; use operator macros.
    # Also split single-letter coefficients (isin → i\sin) without touching arcsin.
    tex = re.sub(r"(?<![\\a-zA-Z])(sin|cos|tan)(?![a-zA-Z])", r"\\\1", tex)
    tex = re.sub(
        r"(?<=(?<![a-zA-Z\\])[A-Za-z])(sin|cos|tan)(?![a-zA-Z])", r"\\\1", tex
    )
    return tex.strip()


def render_box(kind: str, title: str, body: str) -> str:
    # Four colons so nested figures (which use three) still close cleanly.
    if kind in ("exercise", "problem"):
        return _exercise_box(title, body)
    head = f"::::{{admonition}} {title}" if title else "::::{note}"
    lines = [head]
    if title:
        lines.append(f":class: {kind}")
    lines.append("")
    lines.append(body)
    lines.append("::::")
    return "\n".join(lines)


def _exercise_box(title: str, body: str) -> str:
    """LibreTexts box-exercise → MyST ``{exercise}`` admonition."""
    enumerator = ""
    m = re.search(r"(\d+(?:\.[0-9A-Za-z]+)+)\s*$", title)
    if m:
        enumerator = m.group(1)
        title = title[: m.start()].strip(" :")
    title = re.sub(r"^(Exercise|Problem)\s*", "", title, flags=re.I).strip()
    lines = ["::::{exercise}" + (f" {title}" if title else "")]
    if enumerator:
        lines.append(f":label: prb-{enumerator.replace('.', '-')}")
        lines.append(f":enumerator: {enumerator}")
    lines.append("")
    if body:
        lines.append(body)
        lines.append("")
    lines.append("::::")
    return "\n".join(lines)
