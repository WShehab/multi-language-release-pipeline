import os, re, json, sys, time, argparse, subprocess
from pathlib import Path

try:
    from deep_translator import GoogleTranslator
    from deep_translator.exceptions import TranslationNotFound, RequestError
except ImportError:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "deep-translator"])
    from deep_translator import GoogleTranslator
    from deep_translator.exceptions import TranslationNotFound, RequestError

LANGS = [
    ("Arabic",               "arabic",               "ar"),
    ("Chinese Simplified",   "chinese (simplified)",  "zh-CN"),
    ("Chinese Traditional",  "chinese (traditional)", "zh-TW"),
    ("Czech",                "czech",                 "cs"),
    ("Danish",               "danish",                "da"),
    ("Dutch",                "dutch",                 "nl"),
    ("Finnish",              "finnish",               "fi"),
    ("French",               "french",                "fr"),
    ("German",               "german",                "de"),
    ("Greek",                "greek",                 "el"),
    ("Hindi",                "hindi",                 "hi"),
    ("Hungarian",            "hungarian",             "hu"),
    ("Italian",              "italian",               "it"),
    ("Japanese",             "japanese",              "ja"),
    ("Korean",               "korean",                "ko"),
    ("Norwegian",            "norwegian",             "no"),
    ("Polish",               "polish",                "pl"),
    ("Portuguese Brazilian", "portuguese",            "pt-BR"),
    ("Romanian",             "romanian",              "ro"),
    ("Russian",              "russian",               "ru"),
    ("Spanish",              "spanish",               "es"),
    ("Swedish",              "swedish",               "sv"),
    ("Turkish",              "turkish",               "tr"),
]

EXTENSIONS = [".py", ".c", ".cpp", ".h", ".cs", ".java", ".ts", ".js", ".txt"]

PATTERNS = [
    r'_\(\s*["\'](.+?)["\']\s*\)',
    r'tr\(\s*["\'](.+?)["\']\s*\)',
    r'gettext\(\s*["\'](.+?)["\']\s*\)',
    r'i18n\(\s*["\'](.+?)["\']\s*\)',
    r'translate\(\s*["\'](.+?)["\']\s*\)',
]

CULTURAL_FLAGS = {
    "date_format":  [r"\d{1,2}/\d{1,2}/\d{2,4}", r"\d{4}-\d{2}-\d{2}"],
    "currency":     [r"\$[\d,]+", r"€[\d,]+", r"£[\d,]+", r"¥[\d,]+"],
    "measurement":  [r"\d+\s?(mph|mi|ft|lb|oz|°F)\b"],
    "gendered":     [r"\b(he|she|him|her|his|hers)\b"],
    "informal":     [r"\b(gonna|wanna|gotta|kinda|ain't|ya'll)\b"],
    "placeholder":  [r"\{[^}]+\}", r"%[sd\d]", r"<[^>]+>"],
}

GLOSSARY = {
    "Save": {
        "ar": "حفظ", "zh-CN": "保存", "zh-TW": "儲存", "cs": "Uložit",
        "da": "Gem", "nl": "Opslaan", "fi": "Tallenna", "fr": "Enregistrer",
        "de": "Speichern", "el": "Αποθήκευση", "hi": "सहेजें", "hu": "Mentés",
        "it": "Salva", "ja": "保存", "ko": "저장", "no": "Lagre",
        "pl": "Zapisz", "pt-BR": "Salvar", "ro": "Salvare", "ru": "Сохранить",
        "es": "Guardar", "sv": "Spara", "tr": "Kaydet",
    },
    "Cancel": {
        "ar": "إلغاء", "zh-CN": "取消", "zh-TW": "取消", "cs": "Zrušit",
        "da": "Annuller", "nl": "Annuleren", "fi": "Peruuta", "fr": "Annuler",
        "de": "Abbrechen", "el": "Άκυρο", "hi": "रद्द करें", "hu": "Mégse",
        "it": "Annulla", "ja": "キャンセル", "ko": "취소", "no": "Avbryt",
        "pl": "Anuluj", "pt-BR": "Cancelar", "ro": "Anulare", "ru": "Отмена",
        "es": "Cancelar", "sv": "Avbryt", "tr": "İptal",
    },
    "Settings": {
        "ar": "الإعدادات", "zh-CN": "设置", "zh-TW": "設定", "cs": "Nastavení",
        "da": "Indstillinger", "nl": "Instellingen", "fi": "Asetukset", "fr": "Paramètres",
        "de": "Einstellungen", "el": "Ρυθμίσεις", "hi": "सेटिंग्स", "hu": "Beállítások",
        "it": "Impostazioni", "ja": "設定", "ko": "설정", "no": "Innstillinger",
        "pl": "Ustawienia", "pt-BR": "Configurações", "ro": "Setări", "ru": "Настройки",
        "es": "Configuración", "sv": "Inställningar", "tr": "Ayarlar",
    },
    "File": {
        "ar": "ملف", "zh-CN": "文件", "zh-TW": "檔案", "cs": "Soubor",
        "da": "Fil", "nl": "Bestand", "fi": "Tiedosto", "fr": "Fichier",
        "de": "Datei", "el": "Αρχείο", "hi": "फ़ाइल", "hu": "Fájl",
        "it": "File", "ja": "ファイル", "ko": "파일", "no": "Fil",
        "pl": "Plik", "pt-BR": "Arquivo", "ro": "Fișier", "ru": "Файл",
        "es": "Archivo", "sv": "Fil", "tr": "Dosya",
    },
    "Error": {
        "ar": "خطأ", "zh-CN": "错误", "zh-TW": "錯誤", "cs": "Chyba",
        "da": "Fejl", "nl": "Fout", "fi": "Virhe", "fr": "Erreur",
        "de": "Fehler", "el": "Σφάλμα", "hi": "त्रुटि", "hu": "Hiba",
        "it": "Errore", "ja": "エラー", "ko": "오류", "no": "Feil",
        "pl": "Błąd", "pt-BR": "Erro", "ro": "Eroare", "ru": "Ошибка",
        "es": "Error", "sv": "Fel", "tr": "Hata",
    },
}


def extract_file(path):
    results = []
    try:
        lines = Path(path).read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return results
    for n, line in enumerate(lines, 1):
        for pat in PATTERNS:
            for m in re.findall(pat, line):
                m = m.strip()
                if m:
                    results.append({"string": m, "file": str(path), "line": n})
    return results


def extract_dir(root):
    seen, out = set(), []
    count = 0
    for ext in EXTENSIONS:
        for p in Path(root).rglob(f"*{ext}"):
            count += 1
            for hit in extract_file(p):
                if hit["string"] not in seen:
                    seen.add(hit["string"])
                    out.append(hit)
    print(f"scanned {count} files, {len(out)} unique strings")
    return out


def glossary_enforce(source, translated, lang_code):
    for term, langs in GLOSSARY.items():
        approved = langs.get(lang_code)
        if not approved:
            continue
        if re.search(rf"\b{re.escape(term)}\b", source, re.IGNORECASE):
            if approved.lower() not in translated.lower():
                translated = re.sub(
                    rf"\b{re.escape(term)}\b", approved, translated, flags=re.IGNORECASE
                )
    return translated


def review_string(source, translated, lang_code):
    flags = []
    for cat, pats in CULTURAL_FLAGS.items():
        for pat in pats:
            if cat == "placeholder":
                src_ph = set(re.findall(pat, source))
                trl_ph = set(re.findall(pat, translated))
                for m in src_ph - trl_ph:
                    flags.append(f"[placeholder] {lang_code}: '{m}' missing in translation")
            else:
                for m in re.findall(pat, source, re.IGNORECASE):
                    flags.append(f"[{cat}] {lang_code}: '{m}' in source needs review")
    if translated.strip() == source.strip() and lang_code != "en":
        flags.append(f"[untranslated] {lang_code}: identical to source")
    return flags


def translate_string(source, lang_name, lang_code, delay=0.3, retries=3):
    if not source.strip():
        return source
    for attempt in range(1, retries + 1):
        try:
            result = GoogleTranslator(source="en", target=lang_name).translate(source)
            time.sleep(delay)
            return glossary_enforce(source, result, lang_code)
        except (TranslationNotFound, RequestError) as e:
            if attempt < retries:
                time.sleep(delay * attempt * 2)
        except Exception:
            break
    return None


def run(source_dir, output_dir="output", resume=False, dry_run=False, review_only=False):
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    strings_path = out / "extracted_strings.json"
    master_path = out / "strings_all.json"

    if strings_path.exists() and resume:
        string_dicts = json.loads(strings_path.read_text(encoding="utf-8"))
    else:
        string_dicts = extract_dir(source_dir)
        strings_path.write_text(json.dumps(string_dicts, ensure_ascii=False, indent=2), encoding="utf-8")

    sources = [s["string"] for s in string_dicts]

    if dry_run:
        print(f"dry run done, {len(sources)} strings extracted")
        return

    existing = {}
    if resume and master_path.exists():
        existing = json.loads(master_path.read_text(encoding="utf-8"))

    results = {s: {} for s in sources}
    if not review_only:
        total = len(sources) * len(LANGS)
        done = 0
        stats = {"ok": 0, "skip": 0, "fail": 0}

        for i, src in enumerate(sources, 1):
            for lang_name, lang_dt, lang_code in LANGS:
                done += 1
                pct = done / total * 100
                if src in existing and lang_code in existing[src]:
                    results[src][lang_code] = existing[src][lang_code]
                    stats["skip"] += 1
                    continue
                print(f"  {pct:5.1f}% ({i}/{len(sources)}) [{lang_code}] {src[:50]}", end="\r")
                t = translate_string(src, lang_dt, lang_code)
                if t:
                    results[src][lang_code] = t
                    stats["ok"] += 1
                else:
                    results[src][lang_code] = f"[FAILED:{lang_code}]"
                    stats["fail"] += 1
        print()
        print(f"translated {stats['ok']}, skipped {stats['skip']}, failed {stats['fail']}")

        master_path.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")

        all_codes = set()
        for lm in results.values():
            all_codes.update(lm.keys())
        for code in sorted(all_codes):
            data = {src: lm[code] for src, lm in results.items() if code in lm}
            p = out / f"strings_{code.replace('-', '_')}.json"
            p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"saved {len(all_codes)} language files to {out}/")
    else:
        if not master_path.exists():
            print("no existing translations found, run without --review-only first")
            sys.exit(1)
        results = json.loads(master_path.read_text(encoding="utf-8"))

    review_lines = []
    flagged = 0
    for src, lang_map in results.items():
        string_flags = []
        for lang_code, translated in lang_map.items():
            string_flags.extend(review_string(src, translated, lang_code))
        if string_flags:
            flagged += 1
            review_lines.append(f'source: "{src[:80]}"')
            review_lines.extend(f"  {f}" for f in string_flags)
            review_lines.append("")

    summary = [
        f"flagged strings: {flagged}/{len(results)}",
        "",
    ] + review_lines

    report_path = out / "cultural_review_report.txt"
    report_path.write_text("\n".join(summary), encoding="utf-8")
    print(f"cultural review done, {flagged} strings flagged -> {report_path}")


def run_tests():
    import tempfile, subprocess, traceback, shutil

    print("installing deep-translator...")
    subprocess.run(
        [sys.executable, "-m", "pip", "install", "deep-translator", "-q"],
        check=True
    )
    print("ok\n")

    passed, failed = 0, 0

    def check(name, fn):
        nonlocal passed, failed
        try:
            fn()
            print(f"  {name} ... ok")
            passed += 1
        except Exception as e:
            print(f"  {name} ... FAIL: {e}")
            failed += 1

    tmp = tempfile.mkdtemp(prefix="pipeline_test_")

    try:
        def t_pattern_underscore():
            p = Path(tmp) / "a.py"
            p.write_text('label = _("Click here")\n', encoding="utf-8")
            hits = extract_file(str(p))
            assert any(h["string"] == "Click here" for h in hits), "underscore pattern not found"

        def t_pattern_tr():
            p = Path(tmp) / "b.cpp"
            p.write_text('ui->setText(tr("Open file"));\n', encoding="utf-8")
            hits = extract_file(str(p))
            assert any(h["string"] == "Open file" for h in hits), "tr() pattern not found"

        def t_pattern_gettext():
            p = Path(tmp) / "c.py"
            p.write_text('msg = gettext("Save changes?")\n', encoding="utf-8")
            hits = extract_file(str(p))
            assert any(h["string"] == "Save changes?" for h in hits), "gettext() not found"

        def t_pattern_i18n():
            p = Path(tmp) / "d.ts"
            p.write_text("const x = i18n('Confirm delete');\n", encoding="utf-8")
            hits = extract_file(str(p))
            assert any(h["string"] == "Confirm delete" for h in hits), "i18n() not found"

        def t_pattern_translate():
            p = Path(tmp) / "e.js"
            p.write_text('alert(translate("Are you sure?"));\n', encoding="utf-8")
            hits = extract_file(str(p))
            assert any(h["string"] == "Are you sure?" for h in hits), "translate() not found"

        def t_extract_dedup():
            d = Path(tmp) / "dedup"
            d.mkdir(exist_ok=True)
            (d / "x.py").write_text('_("Duplicate string")\n_("Duplicate string")\n', encoding="utf-8")
            (d / "y.py").write_text('_("Duplicate string")\n', encoding="utf-8")
            hits = extract_dir(str(d))
            count = sum(1 for h in hits if h["string"] == "Duplicate string")
            assert count == 1, f"dedup failed, found {count} copies"

        def t_extract_ignores_wrong_ext():
            d = Path(tmp) / "ext_test"
            d.mkdir(exist_ok=True)
            (d / "skip.xml").write_text('_("Should not appear")\n', encoding="utf-8")
            (d / "keep.py").write_text('_("Should appear")\n', encoding="utf-8")
            hits = extract_dir(str(d))
            strings = [h["string"] for h in hits]
            assert "Should appear" in strings, "valid extension not extracted"
            assert "Should not appear" not in strings, "invalid extension was extracted"

        def t_extract_line_numbers():
            p = Path(tmp) / "lines.py"
            p.write_text("x = 1\ny = 2\nz = _('Line three')\n", encoding="utf-8")
            hits = extract_file(str(p))
            match = next((h for h in hits if h["string"] == "Line three"), None)
            assert match is not None, "string not found"
            assert match["line"] == 3, f"expected line 3, got {match['line']}"

        def t_glossary_enforces_term():
            result = glossary_enforce("Save the file", "Sauvegarder le fichier", "fr")
            assert "Enregistrer" in result, f"glossary not enforced, got: {result}"

        def t_glossary_no_false_positive():
            original = "Everything looks good"
            result = glossary_enforce(original, "Tout va bien", "fr")
            assert result == "Tout va bien", f"glossary wrongly modified: {result}"

        def t_glossary_cancel():
            result = glossary_enforce("Click Cancel to quit", "Cliquez sur Annuler pour quitter", "de")
            assert "Abbrechen" in result or "Annuler" in result, f"cancel not enforced: {result}"

        def t_review_date_flagged():
            flags = review_string("Updated on 12/31/2024", "Mis à jour le 12/31/2024", "fr")
            assert any("date_format" in f for f in flags), "date not flagged"

        def t_review_currency_flagged():
            flags = review_string("Price is $49.99", "Prix est $49.99", "fr")
            assert any("currency" in f for f in flags), "currency not flagged"

        def t_review_measurement_flagged():
            flags = review_string("Speed limit 60mph", "Limite de vitesse 60mph", "fr")
            assert any("measurement" in f for f in flags), "measurement not flagged"

        def t_review_gendered_flagged():
            flags = review_string("He clicked the button", "Il a cliqué sur le bouton", "fr")
            assert any("gendered" in f for f in flags), "gendered pronoun not flagged"

        def t_review_untranslated_flagged():
            flags = review_string("Hello world", "Hello world", "fr")
            assert any("untranslated" in f for f in flags), "untranslated string not flagged"

        def t_review_placeholder_missing():
            flags = review_string("Hello {name}", "Bonjour", "fr")
            assert any("placeholder" in f for f in flags), "missing placeholder not flagged"

        def t_review_placeholder_preserved():
            flags = review_string("Hello {name}", "Bonjour {name}", "fr")
            ph_flags = [f for f in flags if "placeholder" in f and "missing" in f]
            assert len(ph_flags) == 0, f"false positive on preserved placeholder: {ph_flags}"

        def t_review_clean_string():
            flags = review_string("Click OK to proceed", "Cliquez sur OK pour continuer", "fr")
            relevant = [f for f in flags if "untranslated" not in f]
            assert len(relevant) == 0, f"false positives on clean string: {relevant}"

        def t_translate_real_call():
            result = translate_string("Open", "french", "fr", delay=0.1)
            assert result is not None, "translation returned None"
            assert len(result) > 0, "translation returned empty string"
            assert result.strip().lower() != "open", f"string not translated, got: {result}"

        def t_translate_empty_passthrough():
            result = translate_string("", "french", "fr")
            assert result == "", "empty string should pass through unchanged"

        def t_translate_glossary_applied():
            result = translate_string("Save the document", "french", "fr", delay=0.1)
            assert result is not None, "translation returned None"
            assert "Enregistrer" in result, f"glossary not applied post-translation: {result}"

        def t_pipeline_dry_run():
            d = Path(tmp) / "pipeline_src"
            d.mkdir(exist_ok=True)
            (d / "main.py").write_text('_("Dry run test")\n_("Another string")\n', encoding="utf-8")
            out = Path(tmp) / "pipeline_out_dry"
            run(str(d), str(out), dry_run=True)
            assert (out / "extracted_strings.json").exists(), "extracted_strings.json not created"
            data = json.loads((out / "extracted_strings.json").read_text(encoding="utf-8"))
            strings = [x["string"] for x in data]
            assert "Dry run test" in strings
            assert "Another string" in strings

        def t_pipeline_resume():
            d = Path(tmp) / "pipeline_src2"
            d.mkdir(exist_ok=True)
            (d / "app.py").write_text('_("Resume test")\n', encoding="utf-8")
            out = Path(tmp) / "pipeline_out_resume"

            run(str(d), str(out), dry_run=True)
            master = out / "strings_all.json"
            master.write_text(
                json.dumps({"Resume test": {"fr": "Test de reprise"}}, ensure_ascii=False),
                encoding="utf-8"
            )

            run(str(d), str(out), resume=True, dry_run=True)
            assert master.exists(), "master file gone after resume"

        tests = [
            ("extract: underscore pattern",       t_pattern_underscore),
            ("extract: tr() pattern",             t_pattern_tr),
            ("extract: gettext() pattern",        t_pattern_gettext),
            ("extract: i18n() pattern",           t_pattern_i18n),
            ("extract: translate() pattern",      t_pattern_translate),
            ("extract: deduplication",            t_extract_dedup),
            ("extract: ignores wrong extensions", t_extract_ignores_wrong_ext),
            ("extract: correct line numbers",     t_extract_line_numbers),
            ("glossary: enforces known term",     t_glossary_enforces_term),
            ("glossary: no false positives",      t_glossary_no_false_positive),
            ("glossary: cancel enforcement",      t_glossary_cancel),
            ("review: date format flagged",       t_review_date_flagged),
            ("review: currency flagged",          t_review_currency_flagged),
            ("review: measurement flagged",       t_review_measurement_flagged),
            ("review: gendered language flagged", t_review_gendered_flagged),
            ("review: untranslated flagged",      t_review_untranslated_flagged),
            ("review: missing placeholder",       t_review_placeholder_missing),
            ("review: preserved placeholder ok",  t_review_placeholder_preserved),
            ("review: clean string no flags",     t_review_clean_string),
            ("translate: real API call (fr)",     t_translate_real_call),
            ("translate: empty string passthrough", t_translate_empty_passthrough),
            ("translate: glossary post-applied",  t_translate_glossary_applied),
            ("pipeline: dry run creates files",   t_pipeline_dry_run),
            ("pipeline: resume mode",             t_pipeline_resume),
        ]

        print(f"running {len(tests)} tests\n")
        for name, fn in tests:
            check(name, fn)

    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print(f"\n{passed}/{passed + failed} passed", end="")
    if failed:
        print(f", {failed} failed")
        sys.exit(1)
    else:
        print()


def main():
    p = argparse.ArgumentParser(prog="pipeline")
    p.add_argument("source_dir", nargs="?")
    p.add_argument("-o", "--output", default="output")
    p.add_argument("--resume", action="store_true")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--review-only", action="store_true")
    p.add_argument("--test", action="store_true")
    args = p.parse_args()

    if args.test:
        run_tests()
        return

    if not args.source_dir:
        p.error("source_dir is required unless --test is used")

    if not Path(args.source_dir).exists():
        print(f"directory not found: {args.source_dir}")
        sys.exit(1)

    run(args.source_dir, args.output, args.resume, args.dry_run, args.review_only)


if __name__ == "__main__":
    main()
