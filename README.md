<div align="center">

# Multi-Language Release Pipeline

[![Python](https://img.shields.io/badge/Python-3.10+-blue?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20Linux%20%7C%20macOS-lightgrey?style=for-the-badge)](https://github.com/WShehab/multi-language-release-pipeline)
[![License](https://img.shields.io/github/license/WShehab/multi-language-release-pipeline?style=for-the-badge)](LICENSE)
[![Stars](https://img.shields.io/github/stars/WShehab/multi-language-release-pipeline?style=for-the-badge)](https://github.com/WShehab/multi-language-release-pipeline/stargazers)

End-to-end localization pipeline for desktop apps. Scans source code, translates into 23 languages, enforces glossary terms, and flags strings that need human review — all in one script.

</div>

---

## Languages

Arabic, Chinese (Simplified), Chinese (Traditional), Czech, Danish, Dutch, Finnish, French, German, Greek, Hindi, Hungarian, Italian, Japanese, Korean, Norwegian, Polish, Portuguese (Brazilian), Romanian, Russian, Spanish, Swedish, Turkish

---

## Features

- **String extraction** — scans `.py`, `.c`, `.cpp`, `.h`, `.cs`, `.java`, `.ts`, `.js` for `_()`, `tr()`, `gettext()`, `i18n()`, `translate()` patterns
- **Glossary enforcement** — key terms like Save, Cancel, Settings are protected from machine translation overrides
- **Cultural review** — flags date formats, currencies, imperial units, gendered pronouns, slang, and broken placeholders
- **Resume support** — picks up where it left off if interrupted
- **Per-language output** — one JSON file per language plus a master file

---

## Requirements

- Python 3.10+

No manual installs. The script handles its own dependencies on first run.

---

## Usage

### Basic run

Point it at any folder that contains your app's source files:

```
python pipeline.py ./src
```

That's it. When it finishes you'll have an `output/` folder with 23 JSON files and a review report.

---

### What the output looks like

```
output/
├── strings_ar.json
├── strings_zh_CN.json
├── strings_de.json
├── strings_fr.json
├── ... (one file per language)
├── strings_all.json
└── cultural_review_report.txt
```

Each file maps your source strings to their translations:

```json
{
  "Save": "Guardar",
  "Cancel": "Cancelar",
  "Error loading file": "Error al cargar el archivo"
}
```

---

### Flags

```
python pipeline.py ./src --resume
```
Skips strings that were already translated. Use this if a run gets interrupted.

```
python pipeline.py ./src --dry-run
```
Extracts strings and shows you what would be translated, without making any API calls.

```
python pipeline.py ./src --review-only
```
Skips translation and re-runs the cultural review on whatever is already in `output/`. Useful if you want to re-check after editing translations manually.

```
python pipeline.py ./src -o ./locales
```
Changes the output directory. Default is `output/`.

---

### Quick test (no source code needed)

Create a file called `src/test.py` with this content:

```python
label = _("Save")
msg = _("Hello world")
err = gettext("Error loading file")
btn = tr("Cancel")
```

Then run:

```
python pipeline.py ./src
```

The terminal will show live progress. When it's done, open `output/strings_fr.json` to confirm French translations are there.

---

### Glossary

The script has a built-in glossary for common UI terms (Save, Cancel, Settings, File, Error). These are always translated using pre-approved translations regardless of what Google Translate returns.

To add your own terms, open `pipeline.py` and find the `GLOSSARY` dict at the top. Add your term and its translation for each of the 23 language codes.

---

### Cultural review report

`output/cultural_review_report.txt` lists anything that might need a human to check:

- Date formats (`12/31/2024`) — not all regions write dates this way
- Currency symbols (`$`, `€`) — may need localizing
- Imperial units (`mph`, `ft`, `lb`) — most regions use metric
- Gendered pronouns (`he`, `she`) — some languages handle gender differently
- Informal language (`gonna`, `wanna`) — may not translate naturally
- Missing placeholders — if `{username}` was in the source but not the translation

A flagged string doesn't mean it's wrong. It means it's worth a look before shipping.

---

## License

[MIT](LICENSE)
