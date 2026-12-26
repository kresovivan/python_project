"""Рендеринг схем положения рта для артикуляционных подсказок.

Источник: сагиттальный разрез из Wikimedia Commons (Adultvocaltract.jpeg
от Trent Scholl, CC BY-SA). Это профессиональная анатомическая схема
с уже нарисованными нёбом, языком, надгортанником и глоткой - теми
частями, которые раньше приходилось рисовать с нуля и получалось плохо.

Подход: берём готовую анатомию как фон и поверх показываем артикуляцию:
- язык в нужной позиции (красный, поверх существующего);
- стрелка воздуха (синяя);
- губы (розовые) для огублённых;
- IPA-чип с подписью внизу.

Каждая форма - это простой кадр: одна и та же анатомия, разные
«активные зоны» (цвет, позиция языка, стрелка).
"""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from core.articulation import ArticulationHint

# Размер одной картинки на экране: 480 px. Крупнее — чтобы буквы и
# текстовые подписи было видно даже при масштабе 200%.
HINT_SIZE = 480

FONT_REGULAR = r"C:\Windows\Fonts\segoeui.ttf"
FONT_BOLD = r"C:\Windows\Fonts\segoeuib.ttf"


def _load_base() -> Image.Image:
    """Загрузить базовую анатомическую схему из ассета."""
    here = Path(__file__).resolve().parent.parent
    path = here / "assets" / "articulation_dl" / "Adultvocaltract_clean.jpeg"
    if not path.exists():
        # Нет файла - делаем «честную пустышку» белого цвета, чтобы не падать.
        return Image.new("RGBA", (HINT_SIZE, HINT_SIZE), (255, 255, 255, 255))
    img = Image.open(path).convert("RGBA")
    # Чтобы лицо было рыжеватым в стиле Кисунчика, накладываем тёплый фильтр.
    # Сначала делаем белое фон-«бумагой» ярче.
    return img


_BASE = None


def _base() -> Image.Image:
    global _BASE
    if _BASE is None:
        _BASE = _load_base()
    return _BASE.copy()


def _ellipse(d, cx, cy, rx, ry, fill=None, outline=None, width=2):
    d.ellipse((cx - rx, cy - ry, cx + rx, cy + ry),
              fill=fill, outline=outline, width=width)


def _polygon(d, points, fill=None, outline=None, width=2):
    d.polygon(points, fill=fill, outline=outline, width=width)


def _line(d, x1, y1, x2, y2, fill=None, width=2):
    d.line((x1, y1, x2, y2), fill=fill, width=width)


def _arrow(d, x1, y1, x2, y2, fill, width=8):
    """Толстая стрелка-путь с треугольным наконечником."""
    _line(d, x1, y1, x2, y2, fill=fill, width=width)
    # Наконечник: треугольник на острие, повёрнутый в направлении стрелки.
    dx, dy = x2 - x1, y2 - y1
    n = max(1e-6, (dx * dx + dy * dy) ** 0.5)
    ux, uy = dx / n, dy / n
    px, py = -uy, ux
    tip = [
        (x2, y2),
        (x2 - ux * 22 + px * 12, y2 - uy * 22 + py * 12),
        (x2 - ux * 22 - px * 12, y2 - uy * 22 - py * 12),
    ]
    d.polygon(tip, fill=fill)


# Палитра.
COLOR_TONGUE = (220, 80, 100, 255)
COLOR_TONGUE_OUTLINE = (170, 50, 70, 255)
COLOR_LIPS = (236, 110, 130, 255)
COLOR_LIPS_OUTLINE = (190, 70, 90, 255)
COLOR_AIR = (60, 110, 180, 255)
COLOR_AIR_DARK = (40, 80, 140, 255)
COLOR_LABEL = (0, 0, 0, 255)
COLOR_CHIP_FILL = (255, 248, 236, 245)
COLOR_CHIP_OUTLINE = (210, 150, 100, 255)


def _render_base(width: int) -> Image.Image:
    """Базовый холст: анатомическая схема, вписанная в квадрат width×width,
    с белой подложкой вокруг. Цельный фон позволяет клеить картинки в полосу."""
    base = _base()
    bw, bh = base.size
    side = max(bw, bh)
    sq = Image.new("RGBA", (side, side), (255, 255, 255, 255))
    sq.alpha_composite(base, ((side - bw) // 2, (side - bh) // 2))
    return sq.resize((width, width), Image.LANCZOS)


# Ориентиры на базовой картинке (377×500). Вид СЛЕВА: нос сверху слева,
# затылок справа. На исходной схеме буквы H/S/T/J/E/G были удалены, но
# ориентиры остались на тех же местах:
# - передний край верхних зубов (рот) ~ (75, 165);
# - свод нёба у зубов ~ (180, 100);
# - мягкое нёбо ~ (290, 130);
# - центральная зона для языка ~ (200, 220);
# - задняя стенка глотки ~ (290, 280);
# - горло внизу ~ (220, 400);
# - носовая полость (слева вверху) ~ (100, 60).
_ORIG_W = 377
_ORIG_H = 500


def _px(x: float, y: float, size: int) -> tuple[int, int]:
    """Логическая точка в координатах исходной схемы -> пиксели
    итогового квадратного холста size×size. Изображение масштабируется с
    сохранением пропорций и центрируется."""
    s = size / max(_ORIG_W, _ORIG_H)
    ox = (size - _ORIG_W * s) / 2
    oy = (size - _ORIG_H * s) / 2
    return int(x * s + ox), int(y * s + oy)


def _draw_tongue_oval(img, cx: float, cy: float, rx: float, ry: float,
                      outline=None):
    """Залить язык в нужной позиции поверх базовой анатомии."""
    size = img.size[0]
    d = ImageDraw.Draw(img)
    px, py = _px(cx, cy, size)
    s = size / max(_ORIG_W, _ORIG_H)
    prx, pry = int(rx * s), int(ry * s)
    d.ellipse((px - prx, py - pry, px + prx, py + pry),
              fill=COLOR_TONGUE, outline=outline or COLOR_TONGUE_OUTLINE,
              width=4)


def _draw_tongue_tip_out(img, cx: float, cy: float):
    """Кончик языка между зубами (θ, ð). Клин с широким основанием
    внутри рта и узким остриём, торчащим наружу ВЛЕВО через зубы.
    cx - центр клина ВНУТРИ рта; кончик уходит за передний край зубов."""
    size = img.size[0]
    d = ImageDraw.Draw(img)
    pts = []
    # Внутри рта (широкое основание клина) -> вперёд через зубы (узкий кончик).
    pts.append(_px(cx + 30, cy - 12, size))   # задний край клина, верх
    pts.append(_px(cx + 4, cy - 13, size))    # к верхним зубам
    pts.append(_px(cx - 6, cy - 12, size))    # между зубами
    pts.append(_px(cx - 22, cy - 10, size))   # кончик выходит наружу
    pts.append(_px(cx - 28, cy - 4, size))    # остриё
    pts.append(_px(cx - 22, cy + 4, size))    # симметрично снизу
    pts.append(_px(cx - 6, cy + 10, size))
    pts.append(_px(cx + 4, cy + 11, size))    # к нижним зубам
    pts.append(_px(cx + 30, cy + 10, size))   # задний край, низ
    d.polygon(pts, fill=COLOR_TONGUE, outline=COLOR_TONGUE_OUTLINE, width=4)


def _draw_lips_rounded(img, cx: float, cy: float, r: float):
    """Губы трубочкой: розовое кольцо с дыркой."""
    size = img.size[0]
    d = ImageDraw.Draw(img)
    px, py = _px(cx, cy, size)
    s = size / max(_ORIG_W, _ORIG_H)
    pr = int(r * s)
    d.ellipse((px - pr, py - pr, px + pr, py + pr),
              fill=COLOR_LIPS, outline=COLOR_LIPS_OUTLINE, width=4)
    pr2 = int(pr * 0.36)
    d.ellipse((px - pr2, py - pr2, px + pr2, py + pr2),
               fill=(60, 30, 35, 255))


def _draw_lips_pushed(img, cx: float, cy: float):
    """Губы вытянуты вперёд (ш, ч): розовый выступ."""
    size = img.size[0]
    d = ImageDraw.Draw(img)
    px, py = _px(cx, cy, size)
    d.ellipse((px - 22, py - 14, px + 22, py + 14),
              fill=COLOR_LIPS, outline=COLOR_LIPS_OUTLINE, width=4)
    d.ellipse((px - 6, py - 5, px + 14, py + 5),
              fill=(60, 30, 35, 255))


def _draw_air_arrow(img, x1: float, y1: float, x2: float, y2: float,
                    width: float = 10):
    """Синяя стрелка - путь воздуха через рот."""
    size = img.size[0]
    d = ImageDraw.Draw(img)
    p1 = _px(x1, y1, size)
    p2 = _px(x2, y2, size)
    s = size / max(_ORIG_W, _ORIG_H)
    pw = int(width * s)
    _arrow(d, p1[0], p1[1], p2[0], p2[1], fill=COLOR_AIR, width=pw)


def _add_label(img, text: str, sub: str = ""):
    """Подпись «звук + пояснение» снизу картинки, в нижней пустой зоне."""
    size = img.size[0]
    d = ImageDraw.Draw(img)
    f_sym = ImageFont.truetype(FONT_BOLD, 30)
    f_label = ImageFont.truetype(FONT_REGULAR, 14)
    # Плашка под подпись - компактная, в самом низу.
    sym_w = int(d.textlength(text, font=f_sym))
    pad = 12
    margin = 10
    chip_w = sym_w + pad * 2
    chip_h = 38
    chip_x = (size - chip_w) // 2
    chip_y = size - chip_h - margin
    d.rounded_rectangle((chip_x, chip_y, chip_x + chip_w,
                         chip_y + chip_h),
                        radius=14, fill=COLOR_CHIP_FILL,
                        outline=COLOR_CHIP_OUTLINE, width=2)
    d.text((size // 2, chip_y + chip_h // 2), text, fill=COLOR_LABEL,
           font=f_sym, anchor="mm")
    # Подпись русским языком - в плашке под основным чипом.
    if sub:
        d.text((size // 2, chip_y + chip_h + 12), sub,
               fill=COLOR_LABEL, font=f_label, anchor="mt")


# Каталог: имя формы -> (функция рисования, IPA-символ, подпись-описание).
# Подписи в стиле русских учебников: класс звука + положение органов речи.
_FORMS: dict = {
    "tongue_between_teeth":     ("tip",   "θ", "Беззвонкий фрикативный. Кончик языка между зубами"),
    "tongue_between_teeth_voiced": ("tip", "ð", "Звонкий фрикативный. Кончик языка между зубами"),
    "tongue_behind_teeth":      ("near",  "t", "Беззвонкий взрывной. Язык у дёсен"),
    "tongue_alveolar":          ("near",  "d", "Звонкий взрывной. Язык у дёсен"),
    "tongue_palatal":           ("front",  "ʃ", "Беззвонкий шипящий. Язык к нёбу, губы трубочкой"),
    "tongue_velar":             ("back",   "k", "Беззвонкий взрывной. Язык у мягкого нёба"),
    "tongue_uvular":            ("back",   "q", "Беззвонкий взрывной. Язык у корня нёба"),
    "tongue_curled_back":       ("curl",   "ɝ", "Звонкий аппроксимант. Язык загнут назад"),
    "tongue_high_front":        ("front",  "i", "Гласный передний. Язык высоко, рот почти закрыт"),
    "tongue_low_front":         ("low",    "æ", "Гласный передний. Язык низко, рот широко"),
    "tongue_low_back":          ("back_low", "ɑ", "Гласный задний. Язык низко и назад, рот широко"),
    "tongue_low_back_rounded":  ("back_low_r", "ɔ", "Гласный задний огублённый. Губы трубочкой"),
    "tongue_mid_central":       ("mid",    "ə", "Гласный средний. Язык расслаблен, рот полуоткрыт"),
    "lips_open_wide":           ("open_wide", "a", "Гласный передний. Рот широко открыт"),
    "lips_open_mid":            ("open_mid",  "ɛ", "Гласный передний. Рот полуоткрыт"),
    "lips_open_small":          ("open_small","ɪ", "Гласный передний. Рот чуть открыт"),
    "lips_neutral":             ("neutral",   "n", "Звонкий назальный. Язык у нёба, рот закрыт"),
    "lips_rounded":             ("rounded",   "u", "Гласный задний огублённый. Губы трубочкой"),
    "lips_rounded_strong":      ("rounded_s", "u", "Гласный задний. Губы сильной трубочкой"),
    "lips_pushed":              ("pushed",    "ʃ", "Беззвонкий шипящий. Губы вытянуты вперёд"),
    "neutral_schwa":            ("neutral",   "ə", "Гласный средний. Язык расслаблен"),
    "nasal_air":                ("nasal",     "ŋ", "Звонкий назальный. Воздух через нос, язык у мягкого нёба"),
}


def render_hint(shape: str) -> Image.Image:
    """Одна схема положения рта для подсказки. Только анатомия,
    без подписи - подпись добавляется в полосе ниже."""
    if shape not in _FORMS:
        shape = "neutral_schwa"

    mode, _symbol, _label = _FORMS[shape]
    img = _render_base(HINT_SIZE)

    # Координаты под анатомию Adultvocaltract_clean.jpeg (377×500).
    # Рот (передний край зубов): ~(75, 165).
    # Центральная зона для языка: ~(200, 220).
    # Заднее нёбо: ~(290, 130).
    # Глотка (вниз): ~(220, 360).
    # Нос (слева вверху): ~(100, 60).

    if mode == "tip":
        # θ, ð: кончик между зубами. Клин внутри рта, остриё торчит
        # наружу влево через передний край зубов (x≈75).
        _draw_tongue_tip_out(img, 130, 165)
        # Стрелка воздуха: из глотки прямо к выходу через зубы.
        _draw_air_arrow(img, 220, 290, 110, 180, width=8)
    elif mode == "near":
        # t, d: язык у дёсен, обычный рот.
        _draw_tongue_oval(img, 130, 200, 38, 16)
        _draw_air_arrow(img, 240, 320, 110, 200, width=8)
    elif mode == "front":
        # ʃ: язык высоко у нёба, губы вытянуты.
        _draw_tongue_oval(img, 220, 180, 38, 14)
        _draw_air_arrow(img, 240, 320, 130, 220, width=8)
        _draw_lips_pushed(img, 80, 200)
    elif mode == "back":
        # k, q: язык у заднего нёба (там, где кончается твёрдое и
        # начинается мягкое нёбо - сверху-сзади).
        _draw_tongue_oval(img, 240, 200, 36, 18)
        _draw_air_arrow(img, 280, 340, 200, 220, width=8)
    elif mode == "curl":
        # ɝ: загнутый назад (ретрофлекс).
        _draw_tongue_oval(img, 250, 190, 32, 16)
        _draw_air_arrow(img, 280, 330, 170, 210, width=8)
    elif mode == "back_low":
        # ɑ: язык низко и сзади.
        _draw_tongue_oval(img, 260, 280, 40, 16)
        _draw_air_arrow(img, 240, 360, 150, 280, width=8)
    elif mode == "back_low_r":
        # ɔ: огублённый низкий задний.
        _draw_tongue_oval(img, 260, 280, 38, 16)
        _draw_lips_rounded(img, 80, 200, 14)
    elif mode == "mid":
        # ə: шва, язык расслаблен.
        _draw_tongue_oval(img, 200, 250, 40, 16)
        _draw_air_arrow(img, 240, 340, 130, 260, width=8)
    elif mode == "open_wide":
        # a: рот широко открыт.
        _draw_tongue_oval(img, 200, 270, 44, 16)
        _draw_air_arrow(img, 240, 360, 130, 270, width=8)
    elif mode == "open_mid":
        # ɛ.
        _draw_tongue_oval(img, 200, 260, 40, 16)
        _draw_air_arrow(img, 240, 350, 130, 260, width=8)
    elif mode == "open_small":
        # ɪ.
        _draw_tongue_oval(img, 200, 250, 38, 15)
        _draw_air_arrow(img, 240, 350, 130, 250, width=8)
    elif mode == "low":
        # æ: язык сильно вниз-вперёд.
        _draw_tongue_oval(img, 180, 290, 42, 16)
        _draw_air_arrow(img, 240, 360, 110, 290, width=8)
    elif mode == "neutral":
        # m, n: рот закрыт, язык у нёба.
        _draw_tongue_oval(img, 220, 180, 38, 14)
    elif mode == "rounded":
        # u: губы трубочкой, язык высоко сзади.
        _draw_tongue_oval(img, 250, 200, 30, 16)
        _draw_lips_rounded(img, 70, 180, 22)
    elif mode == "rounded_s":
        # u сильнее.
        _draw_tongue_oval(img, 250, 200, 28, 16)
        _draw_lips_rounded(img, 70, 180, 16)
    elif mode == "pushed":
        # ʃ, ʒ: губы вперёд.
        _draw_tongue_oval(img, 220, 180, 38, 14)
        _draw_lips_pushed(img, 80, 200)
        _draw_air_arrow(img, 240, 320, 130, 220, width=8)
    elif mode == "nasal":
        # ŋ: воздух через нос (стрелка идёт в нос).
        _draw_tongue_oval(img, 290, 200, 30, 18)
        # Стрелка от глотки вверх-влево к носу.
        _draw_air_arrow(img, 240, 320, 110, 80, width=8)

    return img


def render_hint_strip(hints: list[ArticulationHint],
                       max_width: int | None = None) -> Image.Image:
    """Горизонтальная полоска подсказок с подписями под каждой картинкой.

    Если полоса получается шире `max_width`, размер каждой картинки
    уменьшается пропорционально. Это защищает от того, чтобы полоса
    вылезала за пределы пузыря со словом или монитора.
    """
    if not hints:
        return Image.new("RGBA", (1, 1), (0, 0, 0, 0))
    pad = 14
    label_h = 150  # высота полосы под картинкой для подписи (1-2 строки)
    n = len(hints)

    # 1) Считаем, влезет ли полоса при полном размере. Если нет -
    #    уменьшаем hint-картинки так, чтобы полоса была <= max_width.
    cell_w_full = HINT_SIZE + pad
    full_w = cell_w_full * n + pad
    if max_width is not None and full_w > max_width:
        # Уменьшаем размер картинок так, чтобы полоса влезла. Запас 4px
        # справа/слева, чтобы текст не обрезался.
        target_w = max_width
        # target_w = n * (size + pad) + pad  =>  size = (target_w - pad*(n+1)) / n
        size = max(120, int((target_w - pad * (n + 1)) / n))
    else:
        size = HINT_SIZE

    cell_w = size + pad
    total_w = cell_w * n + pad
    total_h = size + label_h + pad * 2
    out = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
    f_sym = ImageFont.truetype(FONT_BOLD, max(28, int(size * 48 / 480)))
    f_label = ImageFont.truetype(FONT_BOLD, max(18, int(size * 28 / 480)))
    chip_h = max(36, int(size * 48 / 480))
    chip_pad = max(24, int(size * 32 / 480))
    label_max_w = size - 4   # текст подписи не шире картинки
    for i, hint in enumerate(hints):
        pic = render_hint(hint.shape).resize((size, size), Image.LANCZOS)
        out.alpha_composite(pic, (pad + i * cell_w, pad))
        d = ImageDraw.Draw(out)
        cx = pad + i * cell_w + size // 2
        # Чип с IPA-символом под картинкой.
        sw = int(d.textlength(hint.symbol, font=f_sym))
        chip_y = size + pad + 4
        chip_w_local = sw + chip_pad
        d.rounded_rectangle((cx - chip_w_local / 2, chip_y,
                             cx + chip_w_local / 2, chip_y + chip_h),
                             radius=max(10, int(size * 16 / 480)),
                            fill=COLOR_CHIP_FILL,
                            outline=COLOR_CHIP_OUTLINE, width=2)
        d.text((cx, chip_y + chip_h / 2), hint.symbol, fill=COLOR_LABEL,
               font=f_sym, anchor="mm")
        # Подпись русским языком под чипом - переносим по словам.
        wrapped = _wrap_text(d, hint.label, f_label, label_max_w)
        text_y = chip_y + chip_h + 24 + int(size * 8 / 480)
        # Сначала рисуем белую плашку под текстом - чтобы чёрный текст
        # был виден на любом фоне пузыря.
        _draw_text_background(d, cx, text_y, wrapped, f_label, label_max_w,
                              size, chip_h)
        _draw_wrapped(d, (cx, text_y), wrapped, f_label, COLOR_LABEL)
    return out


def _draw_text_background(d: ImageDraw.ImageDraw, cx: int, y: int,
                          text: str, font, max_w: int,
                          img_w: int, chip_h: int) -> None:
    """Нарисовать белую плашку под текстовой подписью."""
    pad_x = 10
    pad_y = 4
    lines = text.split("\n")
    line_h = font.getbbox("Ay")[3] - font.getbbox("Ay")[1] + 8
    total_h = len(lines) * line_h
    # Найти ширину самой длинной строки.
    max_line_w = 0
    for line in lines:
        lw = int(d.textlength(line, font=font))
        max_line_w = max(max_line_w, lw)
    text_w = max(max_line_w, 40) + pad_x * 2
    box_w = min(text_w, img_w - 4)
    x0 = cx - box_w // 2
    y0 = y - pad_y
    y1 = y + total_h + pad_y
    d.rounded_rectangle((x0, y0, x0 + box_w, y1),
                        radius=6,
                        fill=(255, 255, 255, 240),
                        outline=None, width=0)


def _wrap_text(d: ImageDraw.ImageDraw, text: str, font,
               max_w: int) -> str:
    """Собрать строку, перенося по словам, чтобы она влезла в max_w.
    Возвращает строку с одним разрывом строки ("\n") или без.
    Если и одно слово не влезает - обрезаем с многоточием."""
    words = text.split()
    if not words:
        return ""
    if d.textlength(text, font=font) <= max_w:
        return text
    line1 = ""
    line2_words: list[str] = []
    for w in words:
        trial = (line1 + " " + w).strip() if line1 else w
        if d.textlength(trial, font=font) <= max_w:
            line1 = trial
        else:
            # Не влезает в line1 - переносим в line2.
            line2_words.append(w)
    line2 = " ".join(line2_words)
    if d.textlength(line2, font=font) > max_w:
        # Не влезает даже в одну строку - обрезаем.
        while line2 and d.textlength(line2 + "…", font=font) > max_w:
            line2 = line2[:-1]
        if line2.endswith((" ", ",", ".")):
            line2 = line2[:-1]
        line2 = line2 + "…"
    if line2:
        return line1 + "\n" + line2
    return line1


def _draw_wrapped(d: ImageDraw.ImageDraw, xy: tuple[int, int], text: str,
                  font, fill) -> None:
    """Нарисовать текст с переносами (в тексте могут быть "\n") в указанной
    точке с якорем "mt" (по верхнему центру)."""
    x, y = xy
    bb = font.getbbox("Ay")
    line_h = (bb[3] - bb[1]) + 8  # высота символа + небольшой зазор
    for i, line in enumerate(text.split("\n")):
        ly = y + i * line_h
        d.text((x, ly), line, fill=fill, font=font, anchor="mt")
