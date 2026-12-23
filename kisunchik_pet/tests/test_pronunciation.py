"""Тесты IPA-произношения: сборка из CMUdict и подключение к словарю.

Проверяем: ARPAbet переводится в IPA, произношение попадает в словарь,
слова без произношения не ломаются, а артикуляция находит звуки.
"""

import json
import tempfile
import unittest
from pathlib import Path

from core.articulation import ArticulationGuide
from core.tutor import EnglishTutor

ASSETS = Path(__file__).resolve().parent.parent / "assets"


class TestArpabetToIpa(unittest.TestCase):
    def test_conversion(self):
        """ARPAbet-фонемы переводятся в IPA."""
        from tools.build_articulation import arpabet_to_ipa
        self.assertEqual(arpabet_to_ipa(["TH", "IH1", "NG", "K"]), "θɪŋk")
        self.assertEqual(arpabet_to_ipa(["K", "AE1", "T"]), "kæt")
        # OW - это дифтонг «oʊ», а не «ow».
        self.assertEqual(arpabet_to_ipa(["HH", "EH0", "L", "OW1"]), "hɛloʊ")

    def test_stress_digits_dropped(self):
        """Знаки ударения (0/1/2) в IPA не переносятся."""
        from tools.build_articulation import arpabet_to_ipa
        self.assertEqual(arpabet_to_ipa(["AH0"]), "ʌ")
        self.assertEqual(arpabet_to_ipa(["AH1"]), "ʌ")
        self.assertEqual(arpabet_to_ipa(["AH2"]), "ʌ")

    def test_unknown_phone_skipped(self):
        """Неизвестная фонема не роняет перевод."""
        from tools.build_articulation import arpabet_to_ipa
        self.assertEqual(arpabet_to_ipa(["ZZZ", "K", "AE1"]), "kæ")


class TestPronunciationFile(unittest.TestCase):
    def test_pronunciation_file_exists(self):
        """Файл произношения собран и не пуст."""
        path = ASSETS / "pronunciation.json"
        self.assertTrue(path.exists(),
                        "pronunciation.json не найден - запустите "
                        "python tools/build_articulation.py")
        data = json.loads(path.read_text(encoding="utf-8"))
        self.assertGreater(len(data), 3000)

    def test_real_words_have_ipa(self):
        """Боевой словарь: у большинства слов есть IPA."""
        tutor = EnglishTutor(ASSETS / "words.json",
                             pronunciation_path=ASSETS / "pronunciation.json")
        with_ipa = [w for w in tutor._words if w.ipa]
        self.assertGreater(len(with_ipa) / len(tutor), 0.9,
                           "слишком мало слов с IPA")

    def test_missing_pronunciation_file_is_harmless(self):
        """Нет файла произношения - словари работают, просто без IPA."""
        tutor = EnglishTutor(ASSETS / "words.json",
                             pronunciation_path=Path("/no/such/file.json"))
        self.assertTrue(len(tutor) > 0)
        self.assertFalse(any(w.ipa for w in tutor._words))

    def test_russian_transcription_kept(self):
        """Русская транскрипция в карточке остаётся на месте."""
        tutor = EnglishTutor(ASSETS / "words.json",
                             pronunciation_path=ASSETS / "pronunciation.json")
        word = tutor.word_by_en("print")
        self.assertIsNotNone(word)
        self.assertTrue(word.transcription, "русская транскрипция пропала")
        self.assertTrue(word.ipa, "IPA не подставился")

    def test_articulation_finds_sounds(self):
        """Подсказки находятся для слов с трудными звуками."""
        guide = ArticulationGuide(ASSETS / "articulation.json")
        tutor = EnglishTutor(ASSETS / "words.json",
                             pronunciation_path=ASSETS / "pronunciation.json")
        hits = 0
        for w in tutor._words:
            if not w.ipa:
                continue
            if guide.hints_for(w.ipa):
                hits += 1
        self.assertGreater(hits / len(tutor), 0.85,
                           "подсказки нашлись слишком редко")

    def test_th_sound_recognised(self):
        """Звук «th» (θ) распознаётся - он главный в задаче."""
        guide = ArticulationGuide(ASSETS / "articulation.json")
        tutor = EnglishTutor(ASSETS / "words.json",
                             pronunciation_path=ASSETS / "pronunciation.json")
        word = tutor.word_by_en("length")
        self.assertIsNotNone(word)
        hints = guide.hints_for(word.ipa)
        self.assertTrue(any(h.symbol == "θ" for h in hints),
                        f"θ не найден в {word.ipa}")


if __name__ == "__main__":
    unittest.main()
