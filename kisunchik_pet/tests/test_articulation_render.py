"""Тесты программной отрисовки схем положения рта."""

import unittest

import numpy as np

from core.articulation import ArticulationHint
from core.articulation_render import HINT_SIZE, render_hint, render_hint_strip


class TestRenderHint(unittest.TestCase):
    def test_returns_rgba(self):
        """Каждая схема — RGBA нужного размера."""
        img = render_hint("tongue_between_teeth")
        self.assertEqual(img.mode, "RGBA")
        self.assertEqual(img.size, (HINT_SIZE, HINT_SIZE))

    def test_unknown_shape_does_not_raise(self):
        """Неизвестная форма — нейтральный рот, не падение."""
        img = render_hint("какая-то-ерунда")
        self.assertEqual(img.mode, "RGBA")
        # Внутри есть хоть какие-то непрозрачные пиксели (овал лица).
        alpha = np.asarray(img)[..., 3]
        self.assertGreater(int((alpha > 0).sum()), 100)

    def test_red_pixels_present(self):
        """В схемах с языком или губами есть красные пиксели."""
        for shape in ("tongue_between_teeth", "lips_rounded_strong",
                      "lips_open_wide", "tongue_velar"):
            img = render_hint(shape)
            arr = np.asarray(img)
            red = (arr[..., 0] > 150) & (arr[..., 1] < 120) & (arr[..., 3] > 0)
            self.assertGreater(int(red.sum()), 50,
                               f"нет красного в {shape}")


class TestRenderHintStrip(unittest.TestCase):
    def test_empty_list_returns_minimal_image(self):
        """Пустой список — крошечная прозрачная картинка, не падение."""
        img = render_hint_strip([])
        self.assertEqual(img.mode, "RGBA")
        self.assertEqual(img.size, (1, 1))

    def test_one_hint(self):
        """Одна подсказка — узкая полоска."""
        hints = [ArticulationHint("lips_open_wide", "Рот широко", "æ")]
        img = render_hint_strip(hints)
        self.assertEqual(img.mode, "RGBA")
        self.assertGreater(img.size[0], HINT_SIZE)

    def test_three_hints_grow_widely(self):
        """Три подсказки — полоска примерно в три раза шире одной."""
        hints = [
            ArticulationHint("tongue_between_teeth", "Язык между зубами", "θ"),
            ArticulationHint("lips_rounded_strong", "Губы трубочкой", "w"),
            ArticulationHint("lips_open_wide", "Рот широко", "æ"),
        ]
        img = render_hint_strip(hints)
        self.assertGreater(img.size[0], HINT_SIZE * 3)
        # Подписи помещаются: пикселей с непустым альфа-каналом много.
        alpha = np.asarray(img)[..., 3]
        self.assertGreater(int((alpha > 0).sum()), 1000)

    def test_long_label_wraps(self):
        """Длинная подпись не вылезает за ширину картинки."""
        long_label = ("Очень длинная подпись к подсказке произношения "
                      "которая точно не поместится в одну строку")
        hints = [ArticulationHint("lips_open_wide", long_label, "æ")]
        img = render_hint_strip(hints)
        self.assertGreater(img.size[0], HINT_SIZE)
        self.assertGreater(img.size[1], HINT_SIZE)
