"""Артикуляционные подсказки: из IPA-транскрипции — список форм рта.

Что это в жизни: "учитель фонетики". Берёт транскрипцию слова (например,
"θɪŋk") и выдаёт 1–3 самые важные подсказки: положение языка, форму губ,
участие носа. Сначала — звуки, которых нет в русском (θ, ð, w, æ...),
потом — любые IPA. Неизвестные символы молча пропускаются: старые
транскрипции без IPA продолжают работать, просто без подсказок.

Каталог лежит в assets/articulation.json, подгружается один раз. Шрифты
и рисунки — в core/articulation_render.py: программная отрисовка схем
положения рта, без художника.
"""

import json
from dataclasses import dataclass
from pathlib import Path

# IPA-блоки в Unicode: «Расширенная фонетическая» и не только.
# Греческие θ (U+03B8), ð — отдельный символ (U+00F0), ʃ, ʒ, ŋ, æ, ʌ, ə,
# ɝ, ɹ лежат в IPA Extensions и Spacing Modifier Letters. θ/ð выделены
# в отдельный блок Greek, чтобы их не путать с обычными буквами.
_IPA_RANGES = [
    (0x0250, 0x02AF),  # IPA Extensions
    (0x02B0, 0x02FF),  # Spacing Modifier Letters
    (0x03B0, 0x03FF),  # Greek and Coptic + Extended: θ тут
    (0x00F0, 0x00F0),  # ð (latin small letter eth)
    (0x014B, 0x014B),  # ŋ (latin small letter eng)
]


@dataclass(frozen=True)
class ArticulationHint:
    """Одна подсказка: какую форму рта показать и что написать."""

    shape: str          # ключ рисунка: "tongue_between_teeth"
    label: str          # подпись по-русски: "Язык между зубами"
    symbol: str         # IPA-символ для подписи под рисунком: "θ"


def is_ipa(ch: str) -> bool:
    """Один символ — IPA? Без этого не пропустим θ как «что-то странное»."""
    cp = ord(ch)
    return any(lo <= cp <= hi for lo, hi in _IPA_RANGES)


class ArticulationGuide:
    """Из транскрипции собирает подсказки для рисования."""

    def __init__(self, path: Path):
        self._sounds: dict[str, ArticulationHint] = {}
        self._priority: list[str] = []
        try:
            data = json.loads(Path(path).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            data = None
        if data:
            self._priority = list(data.get("_priority") or [])
            for sym, info in (data.get("sounds") or {}).items():
                self._sounds[sym] = ArticulationHint(
                    shape=info["shape"], label=info["label"], symbol=sym)

    def hints_for(self, transcription: str, max_hints: int = 3) -> list[ArticulationHint]:
        """Подсказки для слова: сначала приоритетные, потом все остальные.

        Приоритет — список звуков, которых в русском нет (θ, ð, w...).
        Они самые полезные: пользователь обычно уже знает, как говорить
        «обычные» звуки, а вот θ/ð/ŋ/æ путает с т/д/н/э.

        Дубли по форме рта склеиваются: «θ» и «ð» оба хотят «язык между
        зубами», и двух одинаковых картинок в полоске не нужно.

        Показываем ВСЕ звуки слова, для которых есть схемы.
        """
        if not transcription:
            return []
        out: list[ArticulationHint] = []
        seen_shapes: set[str] = set()

        # Первый проход: звуки из списка приоритетов.
        for sym in self._priority:
            if sym not in transcription:
                continue
            hint = self._sounds.get(sym)
            if hint is None or hint.shape in seen_shapes:
                continue
            seen_shapes.add(hint.shape)
            out.append(hint)
            if len(out) >= max_hints:
                return out

        # Второй проход: все звуки из транскрипции, для которых есть схемы.
        for ch in transcription:
            hint = self._sounds.get(ch)
            if hint is None or hint.shape in seen_shapes:
                continue
            seen_shapes.add(hint.shape)
            out.append(hint)
            if len(out) >= max_hints:
                break
        return out
