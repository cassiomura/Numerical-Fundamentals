---
name: translate-topic
description: Use when a page, a laboratory, a text of the interface or a chapter of the Numerical Fundamentals wing (numerical_fundamentals/) is added or changed and its Portuguese (pt-BR) text must be written, or when the user asks to translate or check the Portuguese of that wing. Not for the CAE window, whose texts are in cae_fundamentals/gui/translations.py. Gives the exact keys, files and tests of the bilingual (English / Português do Brasil) setup.
---

# Translating Numerical Fundamentals (English and Português do Brasil)

A Claude Code skill, written as a plain procedure: an agent that has no skills reads this file when `AGENTS.md` sends it here.

Code, identifiers, comments, commits and the log stay English. Only what the reader reads is translated, with the
vocabulary of the reference book (Humes et al.): condensação pivotal, termos independentes, mal condicionado,
substituição retroativa, pivoteamento, nós igualmente espaçados, precisão dupla, "cota" for a bound ("limite" for a
limit of stability or of iterations), "Visão geral", "aplicativo" (not "app"), "Início" for the button back to the
cover, "Aplicação em MEF" for the FEA page. The decimal point stays a point. The user does not review the Portuguese:
write it with care and verify it with the tests and a portrait of the page.

## Where a text lives
- `i18n.get_text("key", default, **params)`; the catalogs are `numerical_fundamentals/i18n/locales/<en|pt_BR>/*.json`,
  flat keys, merged per language; a key is defined in one file only.
- **Pages and code notes**: the English text is written in the data and is the *default* of its key
  (`gui/pages_<subject>.py`, `gui/code_notes.py`); only the Portuguese goes to a catalog,
  `locales/pt_BR/content_<subject>.json`. Keys (`<key>` is the chapter's number in the book, the key of
  `chapters.CHAPTERS`: 3 for linear systems, the app's chapter 1): `chapter.<key>.title` (in `pt_BR/chapters.json`),
  `page.<key>.overview.<field>`, `page.<key>.<page>.title | question`,
  `page.<key>.<page>.<section id>.<block id>[.<i>]`, `code.topic.<topic>.<i>.name | text`. The ids of sections and
  blocks are words, never positions: inserting a block does not shift another block's translation. **The `<i>` are
  positions**: the items of a list or of a chain and the parts of a code note are numbered, so inserting one in the
  middle moves the Portuguese of every item after it to the wrong place, and no test notices. Renumber them together.
- **Laboratories, the cover and the interface** (texts that take `{parameters}`): both languages in JSON,
  `locales/en/explorer_<area>.json` and `locales/pt_BR/explorer_<area>.json`, `cover.json`, `ui.json`. Never a text
  written in a widget. `<area>` is the chapter's file (`explorer_linear.json` for linear systems, the subject for the
  others); a key starts with the short name of its lab (`lab.lin.`, `lab.piv.`, `lab.quad.`, `lab.osc.`): copy it
  from the lab's module.

## Steps
1. List what the chapter needs: a scratch script (outside the repository) that prints
   `collect_keys(key)` from `numerical_fundamentals.gui.localize` (the required prose, with its English) and
   `collect_keys(key, required=False)` (the formulas: translate only those with words in `\mathrm{...}`).
2. Write or update the keys in `locales/pt_BR/content_<subject>.json`. Keep the plain notation that `gui/prose.py`
   typesets (`x_n`, `x_{n+1}`, `h^(n+1)`, `f'`, `phi`, `x-bar`) and every `{place}` of the English text.
3. A text of a laboratory: `get_text("lab.<lab>.<name>", **params)` in the code, the key in
   `locales/en/explorer_<area>.json` and its Portuguese in `locales/pt_BR/explorer_<area>.json`. A message is keyed by
   an id, not by an English sentence.
4. A new chapter also enters `TRANSLATED_CHAPTERS` in `tests/numerical/conftest.py`.
5. `python -m ruff check .`, then `python -m pytest tests/numerical/test_i18n.py -p no:faulthandler` and the tests named
   `...speak_portuguese` / `...reads_in_portuguese` of the chapter (`-k portuguese`); the whole suite once before a commit.
6. Look at it in Portuguese: a portrait of the page with the real Qt platform (`prototypes/numerical_fundamentals/portraits_labs.py`, private; not
   `offscreen`, which has no fonts). Without that script: open the window, choose Português in the language box at the
   right end of the product bar and read the page.

## What the tests refuse (`tests/numerical/test_i18n.py`)
- an English key of a catalog without its Portuguese, or with different `{places}`;
- a text a chapter shows without its Portuguese; a Portuguese key that nothing uses (a misspelling, a pruned page);
- a letter that only Portuguese has in a `.py` file of the package; a literal text passed to a widget;
- a key the code asks for that no catalog has.

## Traps
- An edit script goes in a file (never a shell heredoc: it eats `\\`, `'''` and `\f`), runs with `PYTHONUTF8=1`, reads
  and writes with `encoding="utf-8"`, keeps the line endings, and asserts that each replacement matched once.
- The labels of a laboratory are rich text: a `<` starts a tag (write "k abaixo de j" in words). A text drawn on a
  figure is plain: a subscript is a Unicode one. A text with parameters goes through `str.format`: no literal braces.
- Avoid an apostrophe after a single letter in prose (it would be read as a prime, as in `f'`).
- Caches keyed by text must include the language; Computer Modern has no accented letters in plain text (give a
  fallback family); never `.upper()` a text with Greek letters.
- Tests that read labels filter with `isVisibleTo(window)` after `processEvents()`.
