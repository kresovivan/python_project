"""Тесты извлечения артикуляционных подсказок из транскрипции."""

import tempfile
import unittest
from pathlib import Path

from core.articulation import ArticulationGuide, is_ipa


GUIDE_JSON = """{
    "version": 1,
    "_shapes": {
        "tongue_between_teeth": {"label": "Язык между зубами"},
        "lips_rounded_strong": {"label": "Губы трубочкой"},
        "lips_open_wide": {"label": "Рот широко"}
    },
    "sounds": {
        "θ": {"shape": "tongue_between_teeth", "label": "Язык между зубами"},
        "w": {"shape": "lips_rounded_strong", "label": "Губы трубочкой"},
        "æ": {"shape": "lips_open_wide", "label": "Рот широко"},
        "ə": {"shape": "tongue_between_teeth", "label": "Нейтральный"}
    },
    "_priority": ["θ", "w"]
}"""


class TestIsIpa(unittest.TestCase):
    def test_ipa_symbols_detected(self):
        """Латинские символы IPA распознаются как IPA."""
        self.assertTrue(is_ipa("θ"))
        self.assertTrue(is_ipa("ð"))
        self.assertTrue(is_ipa("ʃ"))
        self.assertTrue(is_ipa("ŋ"))
        self.assertTrue(is_ipa("ə"))

    def test_non_ipa_rejected(self):
        """Обычные буквы не считаются IPA."""
        self.assertFalse(is_ipa("a"))
        self.assertFalse(is_ipa("Z"))
        self.assertFalse(is_ipa("й"))
        self.assertFalse(is_ipa(" "))


class TestArticulationGuide(unittest.TestCase):
    def setUp(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.path = Path(tmp) / "articulation.json"
            self.path.write_text(GUIDE_JSON, encoding="utf-8")
            self.guide = ArticulationGuide(self.path)

    def test_priority_first(self):
        """θ в think идёт первым — он в списке приоритетов."""
        hints = self.guide.hints_for("θɪŋk")
        self.assertEqual(hints[0].symbol, "θ")
        self.assertEqual(hints[0].shape, "tongue_between_teeth")

    def test_letters_ignored(self):
        """Обычные буквы в транскрипции не считаются подсказками."""
        hints = self.guide.hints_for("hello")
        self.assertEqual(hints, [])

    def test_missing_sound_ignored(self):
        """Если звука нет в каталоге — он молча пропускается."""
        hints = self.guide.hints_for("ŋk")  # ŋ не в каталоге
        self.assertEqual(hints, [])

    def test_duplicate_shape_skipped(self):
        """Одинаковые формы рта не дублируются."""
        # θ и ə обе хотят «tongue_between_teeth» — берём только первую.
        hints = self.guide.hints_for("θə")
        self.assertEqual(len(hints), 1)
        self.assertEqual(hints[0].symbol, "θ")

    def test_max_hints_limit(self):
        """Не больше max_hints подсказок."""
        hints = self.guide.hints_for("θwæə", max_hints=2)
        self.assertEqual(len(hints), 2)

    def test_missing_file_returns_empty(self):
        """Нет файла — пустой каталог, не падение."""
        empty = ArticulationGuide(Path("/no/such/file.json"))
        self.assertEqual(empty.hints_for("θɪŋk"), [])

    def test_priority_prefers_priority(self):
        """Звук из приоритета идёт раньше обычного, даже если стоит позже."""
        hints = self.guide.hints_for("æθ")  # æ впереди, но θ в приоритете
        self.assertEqual(hints[0].symbol, "θ")

    def test_empty_transcription(self):
        """Пустая транскрипция — пустой результат, не падение."""
        self.assertEqual(self.guide.hints_for(""), [])
