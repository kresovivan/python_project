"""Сборка произношения для слов: ARPAbet (CMUdict) -> IPA -> подсказки.

Зачем это нужно: в assets/words.json третье поле - русская транскрипция
("принт", "инпут"), а не IPA. Извлекать из неё звуки для артикуляции
бессмысленно. Поэтому здесь берём настоящее произношение из CMUdict
(произношение Carnegie Mellon), переводим ARPAbet в IPA и складываем
в отдельный файл assets/pronunciation.json.

Формат результата (словарь -> IPA-строка):
    {"think": "θɪŋk", "cat": "kæt"}

Запуск:
    python tools/build_articulation.py

Файлы:
    assets/pronunciation.json  - произношение слов (создаётся этим скриптом)
    assets/articulation.json   - каталог IPA -> форма рта (уже есть)
"""

import json
import re
from pathlib import Path

# ARPAbet -> IPA. CMUdict использует 39 фонем; у каждой один IPA-эквивалент.
# Ударение (цифра 0/1/2 в конце фонемы) в IPA не переносим - нам важны
# сами звуки, а не ударения.
ARPABET_TO_IPA = {
    # гласные
    "AA": "ɑ",   # бот
    "AE": "æ",   # кот
    "AH": "ʌ",   # бут (безударное - ə, но различать не будем)
    "AO": "ɔ",   # дверь
    "AW": "aʊ",  # сейчас
    "AY": "aɪ",  # ми
    "EH": "ɛ",   # ложа
    "ER": "ɜɹ",  # птица
    "EY": "eɪ",  # отослала
    "IH": "ɪ",   # за
    "IY": "i",   # кофе
    "OW": "oʊ",  # о
    "OY": "ɔɪ",  # бой
    "UH": "ʊ",   # книга
    "UW": "u",   # синь
    # согласные
    "B": "b",  "CH": "tʃ",  "D": "d",   "DH": "ð",  "F": "f",
    "G": "ɡ",  "HH": "h",   "JH": "dʒ", "K": "k",   "L": "l",
    "M": "m",  "N": "n",    "NG": "ŋ",  "P": "p",   "R": "ɹ",
    "S": "s",  "SH": "ʃ",   "T": "t",   "TH": "θ",  "V": "v",
    "W": "w",  "Y": "j",   "Z": "z",   "ZH": "ʒ",
}

# Фонема, за которой идёт гласная, - предшествующая согласная.
VOWELS = {"AA", "AE", "AH", "AO", "AW", "AY", "EH", "ER", "EY",
          "IH", "IY", "OW", "OY", "UH", "UW"}


def arpabet_to_ipa(phones: list[str]) -> str:
    """ARPAbet-фонемы -> строка IPA.

    Двойные фонемы (ER -> ɜɹ) разворачиваем в два символа, остальные
    один в один. Знаки ударения отбрасываем.
    """
    out = []
    for ph in phones:
        base = re.sub(r"[012]$", "", ph)
        ipa = ARPABET_TO_IPA.get(base)
        if ipa:
            out.append(ipa)
    return "".join(out)


def _clean(text: str) -> str:
    """Слово или фраза -> список слов для поиска в словаре."""
    return [w.strip(".,!?;:\"'()[]").lower()
            for w in text.split() if w.strip(".,!?;:\"'()[]")]


def build_pronunciation(words_path: Path, out_path: Path) -> dict:
    """Собрать произношение для всех слов словаря.

    Для многословных фраз произношение склеивается из произношений
    отдельных слов. Если какое-то слово в словаре неизвестно, берём
    только известные части - подсказка по ним всё равно полезна.
    """
    try:
        import cmudict
    except ImportError:
        raise SystemExit(
            "Нужен пакет cmudict:\n"
            "    python -m pip install cmudict")
    entries = dict(cmudict.entries())

    raw = json.loads(words_path.read_text(encoding="utf-8"))
    result = {}
    full = 0
    for item in raw:
        en = item[0]
        parts = _clean(en)
        if not parts:
            continue
        chunks = []
        for w in parts:
            ph = entries.get(w)
            if ph:
                ipa = arpabet_to_ipa(ph)
                if ipa:
                    chunks.append(ipa)
        if not chunks:
            continue
        if len(chunks) == len(parts):
            full += 1
        result[en] = " ".join(chunks)

    out_path.write_text(
        json.dumps(result, ensure_ascii=False, indent=0, sort_keys=True),
        encoding="utf-8")
    print(f"слов с произношением: {len(result)} из {len(raw)}")
    print(f"полностью покрыто: {full} ({full / len(raw):.0%})")
    print(f"записано в {out_path}")
    return result


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    build_pronunciation(root / "assets" / "words.json",
                        root / "assets" / "pronunciation.json")


if __name__ == "__main__":
    main()
