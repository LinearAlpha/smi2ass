"""Language aliases must preserve legacy codes and separate multilingual output."""
from pathlib import Path
import tempfile
import unittest

from smi2ass import AssStyle, smi2ass
from smi2ass.gui_core import default_settings, inspect_source, prepare_source


class LanguageMappingTest(unittest.TestCase):
    """Keep shared language aliases and CLI/GUI naming compatible."""

    def test_legacy_aliases_and_unknown_fallback_are_preserved(self):
        """Verify historical aliases and unknown fallback keep output codes."""
        style = AssStyle(verbose=False)
        expected = {
            "KRCC": "kor", "KOCC": "kor", "KR": "kor", "KO": "kor",
            "KOREANSC": "kor", "KRC": "kor", "ENCC": "eng", "EGCC": "eng",
            "EN": "eng", "EnglishSC": "eng", "ENUSCC": "eng", "ERCC": "eng",
            "CNCC": "chi", "JPCC": "jpn", "UNKNOWNCC": "und",
            "UNKNWN": "und", "COMMENTARY": "commentary", "UnlistedClass": "und",
            # KR/KRCC historically mean Korean here; Kanuri has an unambiguous alias.
            "KAUCC": "kau",
        }
        for alias, language in expected.items():
            with self.subTest(alias=alias):
                self.assertEqual(language, style.get_lang_code(alias.lower()))

    def test_iso_and_regional_aliases_are_case_insensitive(self):
        """Verify ISO and regional class variants normalize regardless of letter case."""
        style = AssStyle(verbose=False)
        groups = {
            # Bibliographic/terminological variants intentionally share the existing output code.
            "fre": ("FR", "FRCC", "FRE", "FRECC", "FRA", "FRACC", "FRFRCC", "FRCACC"),
            "ger": ("DECC", "GERCC", "DEUCC", "DEDECC"),
            "spa": ("ESCC", "SPACC", "ESESCC", "ESMXCC"),
            "por": ("PTCC", "PORCC", "PTPTCC", "PTBRCC"),
            "chi": ("ZHCC", "CHICC", "ZHOCC", "ZHCNCC", "ZHTWCC"),
            "jpn": ("JACC", "JPNCC", "JAJPCC"),
            "ara": ("ARCC", "ARACC", "ARSACC"),
            "hin": ("HICC", "HINCC", "HIINCC"),
            "vie": ("VICC", "VIECC", "VIVNCC"),
            "tha": ("THCC", "THACC", "THTHCC"),
            "ind": ("IDCC", "INDCC", "IDIDCC"),
            "fil": ("FIL", "FILCC", "FILPHCC"),
            "heb": ("HECC", "HEBCC", "HEILCC"),
            "rus": ("RUCC", "RUSCC", "RURUCC"),
            "swa": ("SWCC", "SWACC"), "zul": ("ZUCC", "ZULCC"),
        }
        for language, aliases in groups.items():
            for alias in aliases:
                with self.subTest(alias=alias):
                    self.assertEqual(language, style.get_lang_code(alias.lower()))

    def test_shared_sync_keeps_languages_and_cue_boundaries_separate(self):
        """SAMI can omit closing P tags between languages under a single SYNC."""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "shared.smi"
            path.write_text(
                "<SAMI><BODY>"
                "<SYNC Start=1000><P Class=ENCC>Wait<P Class=frfrcc>Attends"
                "<SYNC Start=2400><P Class=ENCC>&nbsp;<P Class=FRCC>&nbsp;"
                "</BODY></SAMI>",
                encoding="utf-8-sig",
            )
            smi2ass(str(path), verbose=False).to_ass().save(root / "cli")
            source = inspect_source(path)
            self.assertEqual({"eng", "fre"}, set(source.languages))
            gui = prepare_source(source, default_settings())
            for name, text in (("shared-ENG.ass", "Wait"), ("shared-FRE.ass", "Attends")):
                output = (root / "cli" / name).read_text(encoding="utf-8")
                self.assertEqual(output, gui.outputs[name])
                rows = [line.split(",", 9) for line in output.splitlines() if line.startswith("Dialogue:")]
                self.assertEqual(1, len(rows))
                self.assertEqual(["0:00:01.00", "0:00:02.40"], rows[0][1:3])
                self.assertEqual(text, rows[0][-1])

    def test_new_languages_produce_distinct_cli_and_gui_outputs(self):
        """Verify multilingual CLI and GUI conversion agree on filenames and text."""
        captions = {
            "frfrcc": ("fre", "Bonjour à tous."),
            "ESMXCC": ("spa", "¡Hola, buenos días!"),
            "arcc": ("ara", "مرحباً بالعالم"),
            "HIINCC": ("hin", "नमस्ते दुनिया"),
            "vIvNcC": ("vie", "Xin chào thế giới."),
        }
        start = "".join(f"<SYNC Start=1000><P Class={alias}>{text}" for alias, (_, text) in captions.items())
        # Give every language its own blank end cue so all tracks have the same boundaries.
        end = "".join(f"<SYNC Start=2000><P Class={alias}>&nbsp;" for alias in captions)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "languages.smi"
            path.write_text(f"<SAMI><BODY>{start}{end}</BODY></SAMI>", encoding="utf-8-sig")
            smi2ass(str(path), verbose=False).to_ass().save(root / "cli")
            source = inspect_source(path)
            self.assertEqual("", source.error)
            self.assertEqual({lang for lang, _ in captions.values()}, set(source.languages))
            gui = prepare_source(source, default_settings())
            self.assertEqual("", gui.error)
            expected = {f"languages-{language.upper()}.ass" for language, _ in captions.values()}
            self.assertEqual(expected, set(gui.outputs))
            self.assertEqual(expected, {file.name for file in (root / "cli").iterdir()})
            for language, text in captions.values():
                filename = f"languages-{language.upper()}.ass"
                self.assertIn(text, (root / "cli" / filename).read_text(encoding="utf-8"))
                self.assertIn(text, gui.outputs[filename])


if __name__ == "__main__":
    unittest.main()
