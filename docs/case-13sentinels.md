# Case study: 13 Sentinels official comic anthology (Chinese localization)

This document records methodology and aggregate statistics only. It does **not**
contain the original manga, translations, page images, or EPUB.

## Scope

- Source: a legally obtained Japanese EPUB
- 138 spine pages: cover, table of contents, 13 short stories, contributor
  comments, colophon
- 137 full-page images at 1353 x 1920 (one page reused an HD embed)
- OCR: 1308 text items
- Translated/re-typeset: 1252 items
- Kept original: 34 items (sound effects, background art, signatures)
- Final EPUB: 100.6 MB, 280 entries, 138 XHTML, 138 images

## Pipeline

1. EPUB unpack and spine/image manifest
2. Speech-bubble detection + manga OCR
3. Per-page JSON with boxes, original text, translation
4. Bubble-safe text removal
5. Chinese typesetting with manual overrides for titles, contents, comments,
   colophon, and letter pages
6. QA contact sheets and fit report
7. EPUB repack and validation

Colorization is not part of this localization delivery; the optional
colorization experiments are documented in `docs/benchmark.md`.

## Names

Official Chinese names were used consistently: 关之原瑛、乡登莲也、药师寺惠、
鹰宫由贵、东云谅子、冲野司、比治山隆俊、绪方稔二、网口愁、如月兔美、南奈津乃、
三浦庆太郎、鞍部十郎、冬坂五百里.

## Manual pages

- Contents page
- Contributor comments
- Colophon
- Three-column vertical title page
- `part0018` letter: the original is an intentionally misspelled challenge
  letter; it was re-written as an equivalent Chinese challenge letter while
  preserving the letter paper and doodles.

## What is not included

The book, its translation text, and its page images are not part of this
repository. To reproduce the process, obtain the original legally and run the
pipeline locally.
