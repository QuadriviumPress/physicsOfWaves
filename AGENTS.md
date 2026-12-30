# AGENTS.md

## Standard

<!-- Bindery standard -->
This book follows the [QuadriviumPress MyST baseline](https://github.com/QuadriviumPress/bindery/blob/main/doc/myst-baseline.md) and the [presentation skill](https://github.com/QuadriviumPress/bindery/blob/main/skills/quadrivium-myst-presentation/SKILL.md).

Run `npm ci` before using the shared tools. Both `build` and `check` run
`myst-tools check-site`. Keep the page slugs in `scripts/site-check.json`
aligned with the TOC when renaming pages. For reviewed JPEG photographs,
`npx myst-tools photos images/photo.jpg` writes a sibling AVIF. Preserve
the original and its attribution.
<!-- End Bindery standard -->

## Commands

```bash
npm run start
npm run build
npm run verify
npm run check
npm run convert
npm run crawl
```

`npm run check` is the production-equivalent verification and HTML build.

## Intentional differences

- Print exports: `build:exports`, `build:pdf`, `build:docx`.

- `verify` runs `myst-tools structure` for labels, references, links, images, footnotes and fences. `check:project` (`scripts/verify_book.py`) holds the checks that only this book needs: the outline and the equation numbers cited in prose.
- `convert` (`sh scripts/build.sh`) and `crawl` (`python3 scripts/crawl_libretexts.py`) are source-conversion tools. They are not part of `check`.
- Chapters now hold hand corrections (figure captions, alternative text and small
  text fixes) that `convert` does not know about. Running it overwrites them.
  Convert into a copy and compare before replacing any chapter.

## Presentation gap

Problems are `{exercise}` directives with a manual `:enumerator:`. Chapter numbers are typed into headings, and the sampled chapters do not hide answers in `{solution}` dropdowns. Source numbering is kept until a later presentation pass.
