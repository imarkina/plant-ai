"""Убирает из ответа агента технические id: последний рубеж, если модель нарушила инструкцию."""
import re

_UUID = r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}(?![\w-])"
_FIELD = r"(?:plant|task|photo|user|chat)_id(?!\w)"
_LABEL = rf"(?:{_FIELD}|(?:id|айди|идентификатор)(?:[ \t](?:растения|задачи))?(?!\w))"
_QUOTE = r"[`\"'«»]{0,2}"

# Символы в lookbehind не дают испортить ссылки на источники, где id — часть адреса.
_TECH_ID = re.compile(
    r"(?P<lead>[ \t]{0,2}(?:[,;:—–][ \t]{0,2})?)"
    r"(?P<open>[(\[][ \t]?)?"
    rf"{_QUOTE}(?<![\w/=&?.%-])"
    rf"(?:(?:{_LABEL}{_QUOTE}[ \t]{{0,2}}[:=]?[ \t]{{0,2}}{_QUOTE})?{_UUID}|{_FIELD})"
    rf"{_QUOTE}"
    r"(?P<close>[ \t]?[)\]])?"
    r"(?P<tail>[ \t]{0,2}[,;:—–-][ \t]{1,2})?",
    re.IGNORECASE,
)
_LINE_START = re.compile(r"(?:^|\n)[ \t]*(?:[-*•]|\d+[.)])?[ \t]*\Z")

# Длиннее любого совпадения _TECH_ID: столько символов придерживаем, пока идёт поток.
_HOLD_CHARS = 120


def _replacement(match: re.Match) -> str:
    lead, tail = match["lead"], match["tail"] or ""
    if match["open"] and match["close"]:
        return tail
    if match["open"]:
        return lead + match["open"]
    if match["close"]:
        return match["close"].strip() + tail
    if _LINE_START.search(match.string[:match.start()] + lead):
        return lead
    return tail


class TechnicalIdFilter:
    """Фильтр для потока: id может прийти разрезанным между чанками, поэтому хвост придерживаем."""

    def __init__(self) -> None:
        self._text = ""
        self._sent = 0  # сколько символов исходного текста уже обработано

    def feed(self, chunk: str) -> str:
        self._text += chunk
        return self._release(len(self._text) - _HOLD_CHARS)

    def flush(self) -> str:
        return self._release(len(self._text))

    def _release(self, limit: int) -> str:
        out = []
        for match in _TECH_ID.finditer(self._text, self._sent):
            if match.end() > limit:
                limit = min(limit, match.start())
                break
            out.append(self._text[self._sent:match.start()])
            out.append(_replacement(match))
            self._sent = match.end()
        if limit > self._sent:
            out.append(self._text[self._sent:limit])
            self._sent = limit
        return "".join(out)
