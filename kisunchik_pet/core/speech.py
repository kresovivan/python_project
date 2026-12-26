"""Озвучка слов: офлайн-голоса Windows и онлайн-голоса из интернета.

Что это в жизни: два диктора на подхвате.
1. Офлайн: Windows SAPI (SpVoice) прямо в процессе, без дочерних
   программ - антивирусу нечего перехватывать. Один установленный голос
   разнообразим темпом и высотой: медленно, быстро, низко, высоко.
2. Онлайн: Google Translate TTS - бесплатно и без ключа, зато с
   акцентами: американский, британский, австралийский, индийский.
   Акцент задаётся кодом языка (en-us, en-gb, en-au, en-in) - домены
   google.com / google.co.uk / ... сейчас отдают одинаковый звук.
   Мелодия скачивается в mp3 и играется через winmm (есть в любой
   Windows). Нет интернета - сами переключаемся на офлайн.

Речь идёт в отдельном потоке, котик не замирает. Слова складываются
в очередь и произносятся по одному. Счётчик said_count растёт после
каждой реально произнесённой фразы - по нему видно, что звук был.
"""

import ctypes
import queue
import tempfile
import threading
import urllib.parse
import urllib.request
import winreg
from ctypes import wintypes
from pathlib import Path
from xml.sax.saxutils import escape

# Маркер версии движка: по нему в журнале видно, какой код зашит в exe.
ENGINE = "hybrid-2"

_CLSID_SPVOICE = "{96749377-3391-11D2-9EE3-00C04F797396}"
_IID_ISPVOICE = "{6C44DF74-72B9-4992-A1EC-EF996E0422D4}"
_CLSCTX_ALL = 0x17
_SVSF_IS_XML = 8
_SPEAK_VTABLE_INDEX = 20  # IUnknown 3 + ISpNotifySource 7 + ISpEventSource 3 + 7

# Персонажи офлайн-голоса: id, название в меню, темп, высота.
PERSONAS = [
    ("sapi:auto", "Зира - как есть", 0, 0),
    ("sapi:slow", "Зира - медленно и чётко", -2, 0),
    ("sapi:fast", "Зира - быстрая речь", 2, 0),
    ("sapi:low", "Зира - низкий голос", 0, -3),
    ("sapi:high", "Зира - высокий голос", 0, 3),
]

# Онлайн-голоса: третий элемент - код языка Google, от него зависит
# акцент. id вида "gtts:com" оставлены старыми, чтобы не ломать
# сохранённые настройки пользователей.
ONLINE_VOICES = [
    ("gtts:com", "Онлайн - американский акцент", "en-us"),
    ("gtts:co.uk", "Онлайн - британский акцент", "en-gb"),
    ("gtts:com.au", "Онлайн - австралийский акцент", "en-au"),
    ("gtts:co.in", "Онлайн - индийский акцент", "en-in"),
]

_TTS_URL = "https://translate.google.com/translate_tts?ie=UTF-8&client=tw-ob&tl={lang}&q="
_USER_AGENT = {"User-Agent": "Mozilla/5.0"}


def _guid(text: str) -> ctypes.Array:
    """Строка вида {....} в бинарный GUID."""
    buf = ctypes.create_string_buffer(16)
    hr = ctypes.windll.ole32.CLSIDFromString(text, buf)
    if hr != 0:
        raise OSError(f"CLSIDFromString: {hr:#x}")
    return buf


def installed_voices() -> list[dict]:
    """Голоса SAPI из реестра: имя для SSML и красивая подпись.

    Читаем реестр напрямую - это работает даже там, где COM не поднять.
    """
    found = []
    root = r"SOFTWARE\Microsoft\Speech\Voices\Tokens"
    try:
        key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, root)
    except OSError:
        return found
    i = 0
    while True:
        try:
            token = winreg.EnumKey(key, i)
        except OSError:
            break
        i += 1
        try:
            sub = winreg.OpenKey(key, token)
            display = winreg.QueryValueEx(sub, "")[0]
        except OSError:
            continue
        short = display.split(" - ")[0].strip()
        found.append({"id": token, "name": short, "label": display})
    return found


def voice_choices() -> list[tuple[str, str]]:
    """Все варианты голоса для меню: (id для настроек, подпись)."""
    choices = [(spec, label) for spec, label, _rate, _pitch in PERSONAS]
    for token in installed_voices():
        if token["name"] != "Microsoft Zira Desktop":  # Зира уже есть в персонажах
            choices.append((f"sapi:{token['name']}", token["label"]))
    choices += [(spec, label) for spec, label, _tld in ONLINE_VOICES]
    return choices


class _SapiVoice:
    """COM-объект SpVoice и его метод Speak. Живёт в одном потоке."""

    def __init__(self):
        ole32 = ctypes.windll.ole32
        self._ptr = ctypes.c_void_p()
        hr = ole32.CoCreateInstance(_guid(_CLSID_SPVOICE), None, _CLSCTX_ALL,
                                    _guid(_IID_ISPVOICE), ctypes.byref(self._ptr))
        if hr != 0:
            raise OSError(f"CoCreateInstance(SpVoice): {hr:#x}")
        vtbl_holder = ctypes.cast(self._ptr, ctypes.POINTER(ctypes.c_void_p)).contents
        vtable = ctypes.cast(vtbl_holder, ctypes.POINTER(ctypes.c_void_p * 40)).contents
        self._speak = ctypes.WINFUNCTYPE(
            ctypes.c_long, ctypes.c_void_p, wintypes.LPCWSTR,
            wintypes.DWORD, ctypes.c_void_p)(vtable[_SPEAK_VTABLE_INDEX])
        self._release = ctypes.WINFUNCTYPE(
            ctypes.c_ulong, ctypes.c_void_p)(vtable[2])

    def speak(self, text: str, flags: int = _SVSF_IS_XML) -> int:
        return self._speak(self._ptr, text, flags, None)

    def release(self) -> None:
        if self._ptr:
            self._release(self._ptr)
            self._ptr = None


def _ssml(text: str, name: str | None, rate: int, pitch: int) -> str:
    """Собрать SSML: голос по имени или языку, темп и высота."""
    inner = escape(text)
    if pitch:
        inner = f'<pitch absmiddle="{pitch:+d}">{inner}</pitch>'
    if rate:
        inner = f'<rate absspeed="{rate:+d}">{inner}</rate>'
    required = f"Name={name}" if name else "Language=409"
    return f'<voice required="{required}">{inner}</voice>'


def _play_mp3(path: str) -> None:
    """Проиграть mp3 через winmm MCI и подождать конца."""
    mci = ctypes.windll.winmm.mciSendStringW
    buf = ctypes.create_unicode_buffer(256)
    alias = f"tts{id(path) & 0xFFFF}"
    if mci(f'open "{path}" type mpegvideo alias {alias}', buf, 256, 0) != 0:
        raise OSError(f"mci open: {buf.value}")
    try:
        if mci(f"play {alias} wait", buf, 256, 0) != 0:
            raise OSError(f"mci play: {buf.value}")
    finally:
        mci(f"close {alias}", buf, 256, 0)


class Speaker:
    """Произносит английские слова. Безопасно вызывать из любого потока."""

    def __init__(self, voice_spec: str = "sapi:auto"):
        self.voice: str | None = None
        self.ready = False
        self.error: str | None = None
        self.said_count = 0                   # сколько фраз реально произнесено
        self.speech_error: str | None = None  # последняя ошибка синтеза
        self._voice_spec = voice_spec
        self._words: queue.Queue = queue.Queue()
        self._thread: threading.Thread | None = None
        self._generation = 0  # номер поколения диктора (для борьбы с зомби)
        self._start()

    # --- выбор голоса ---

    def set_voice(self, spec: str) -> None:
        """Поменять голос: sapi:auto, sapi:slow, gtts:co.uk и т.п."""
        self._voice_spec = spec

    def _test_online(self) -> None:
        """Проверить, работает ли онлайн-озвучка (GTTS).
        
        Если SAPI не работает, переключаемся на первый доступный GTTS.
        """
        # Переключаемся на онлайн-голос для теста.
        self._voice_spec = "gtts:co.uk"
        lang = "en-gb"
        try:
            self._say_online("test", lang)
            self.voice = "Онлайн (GTTS)"
            self.ready = True
            self.speech_error = None
        except Exception as exc:  # noqa: BLE001
            self.error = f"Онлайн недоступен ({exc}), SAPI тоже не работает"

    # --- поток диктора ---

    def _start(self) -> None:
        self._generation += 1
        gen = self._generation
        # Новая очередь на каждое поколение: старый поток-зомби не
        # украдёт слова у нового.
        words = queue.Queue()
        self._words = words
        self._thread = threading.Thread(target=self._worker,
                                        args=(gen, words), daemon=True)
        self._thread.start()

    def _worker(self, gen: int, words: queue.Queue) -> None:
        ole32 = ctypes.windll.ole32
        ole32.CoInitialize(None)
        sapi = None
        sapi_ok = False
        try:
            sapi = _SapiVoice()
            # Тестируем SAPI: произносим тишину и проверяем результат.
            hr = sapi.speak("", flags=0)
            sapi_ok = (hr == 0)
            if sapi_ok:
                self.voice = "SAPI + онлайн"
                self.ready = True
            else:
                self.error = f"SAPI не работает (hr={hr:#x}), fallback на онлайн"
        except OSError as exc:
            self.error = str(exc)
        finally:
            if sapi is not None:
                sapi.release()
            ole32.CoUninitialize()
        # Если SAPI не работает — пробуем GTTS.
        if not sapi_ok:
            self._test_online()
        # Основной цикл.
        while True:
            text = words.get()
            if text is None:  # команда на завершение
                break
            try:
                self._say_one_gen(sapi, text, sapi_ok)
            except Exception as exc:  # одна фраза не должна убивать поток  # noqa: BLE001
                self.speech_error = str(exc)

    def _say_one(self, sapi: _SapiVoice, text: str) -> None:
        """Произнести одну фразу текущим голосом."""
        spec = self._voice_spec
        if spec.startswith("gtts:"):
            lang = next((code for s, _l, code in ONLINE_VOICES if s == spec),
                        "en-gb")
            try:
                self._say_online(text, lang)
                return
            except Exception as exc:  # онлайн может упасть по любой причине  # noqa: BLE001
                # Нет сети или Google ответил ошибкой - честно говорим
                # офлайн-голосом и пишем, почему.
                self.speech_error = f"онлайн недоступен ({exc}), говорю офлайн"
        # Офлайн: персонаж или конкретный установленный голос.
        rate = pitch = 0
        name = None
        for persona, _label, r, p in PERSONAS:
            if persona == spec:
                rate, pitch = r, p
                break
        else:
            if spec.startswith("sapi:") and spec != "sapi:auto":
                name = spec[5:]
        hr = sapi.speak(_ssml(text, name, rate, pitch))
        if hr == 0:
            self.said_count += 1
            self.speech_error = None
        else:
            hr = sapi.speak(text, flags=0)
            if hr == 0:
                self.said_count += 1
                self.speech_error = None
            else:
                self.speech_error = f"Speak: {hr & 0xFFFFFFFF:#x}"

    def _say_one_gen(self, sapi: _SapiVoice, text: str, sapi_ok: bool) -> None:
        """Произнести одну фразу с учётом состояния SAPI (gen-вариант)."""
        spec = self._voice_spec
        if spec.startswith("gtts:"):
            lang = next((code for s, _l, code in ONLINE_VOICES if s == spec),
                        "en-gb")
            try:
                self._say_online(text, lang)
                return
            except Exception as exc:  # онлайн может упасть по любой причине  # noqa: BLE001
                self.speech_error = f"онлайн недоступен ({exc}), говорю офлайн"
                # Даже если SAPI был ok, онлайн упал - пробуем офлайн.
        # Если SAPI не работает — не пытаемся его использовать.
        if not sapi_ok:
            # SAPI недоступен, но пользователь выбрал офлайн-голос.
            # Пробуем fallback на онлайн.
            if spec.startswith("sapi:"):
                self.speech_error = "SAPI недоступен, пробуем онлайн"
                # Fallback на GTTS.
                lang = "en-gb"
                try:
                    self._say_online(text, lang)
                    return
                except Exception as exc:  # noqa: BLE001
                    self.speech_error = f"оба голоса недоступны: SAPI + {exc}"
                    return
            self.speech_error = "SAPI недоступен, нужен онлайн-голос (gtts:*)"
            return
        # Офлайн: персонаж или конкретный установленный голос.
        rate = pitch = 0
        name = None
        for persona, _label, r, p in PERSONAS:
            if persona == spec:
                rate, pitch = r, p
                break
        else:
            if spec.startswith("sapi:") and spec != "sapi:auto":
                name = spec[5:]
        hr = sapi.speak(_ssml(text, name, rate, pitch))
        if hr == 0:
            self.said_count += 1
            self.speech_error = None
        else:
            hr = sapi.speak(text, flags=0)
            if hr == 0:
                self.said_count += 1
                self.speech_error = None
            else:
                self.speech_error = f"Speak: {hr & 0xFFFFFFFF:#x}"

    def _say_online(self, text: str, lang: str) -> None:
        """Скачать озвучку у Google и проиграть через winmm."""
        url = _TTS_URL.format(lang=lang) + urllib.parse.quote(text)
        req = urllib.request.Request(url, headers=_USER_AGENT)
        with urllib.request.urlopen(req, timeout=10) as response:
            data = response.read()
        if len(data) < 100:
            raise OSError("пустой ответ Google TTS")
        path = Path(tempfile.gettempdir()) / f"kisunchik_tts_{self.said_count}.mp3"
        try:
            path.write_bytes(data)
            _play_mp3(str(path))
        finally:
            try:
                path.unlink()
            except OSError:
                pass
        self.said_count += 1
        self.speech_error = None

    # --- наружу ---

    def say(self, text: str) -> bool:
        """Поставить фразу в очередь на произнесение."""
        text = " ".join(text.split())  # без переводов строк
        if not text:
            return False
        if not self.ready:
            return False
        self._words.put(text)
        return True

    def stop(self) -> None:
        """Выбросить ещё не произнесённые слова из очереди."""
        while True:
            try:
                self._words.get_nowait()
            except queue.Empty:
                return

    def close(self) -> None:
        """Закрыть диктора. После этого объект использовать нельзя."""
        self._words.put(None)  # всегда сигнал завершения
        if self._thread is not None:
            self._thread.join(timeout=2)

    def restart(self) -> None:
        """Перезапустить диктора, если он умер или не поднялся."""
        self.close()
        self.ready = False
        self.error = None
        self._start()
