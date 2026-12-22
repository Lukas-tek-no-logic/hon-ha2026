import json
from pathlib import Path

import logging
from contextlib import suppress

from .typedefs import HonEntityDescription, HonOptionEntityDescription, T

_LOGGER = logging.getLogger(__name__)

_TRANSLATIONS_DIR = Path(__file__).parent / "translations"


def unique_entities(
    base_entities: tuple[T, ...],
    new_entities: tuple[T, ...],
) -> tuple[T, ...]:
    result = list(base_entities)
    existing_entities = [entity.key for entity in base_entities]
    entity: HonEntityDescription
    for entity in new_entities:
        if entity.key not in existing_entities:
            result.append(entity)
    return tuple(result)


def get_readable(
    description: HonOptionEntityDescription, value: float | str
) -> float | str:
    if description.option_list is not None:
        with suppress(ValueError):
            return description.option_list.get(int(value), value)
    return value


def _load_translation_file(lang: str) -> dict:
    """Load translations JSON for the given Home Assistant language code."""
    candidates: list[str] = []
    if lang:
        norm = lang.replace("_", "-")
        candidates.append(norm)
        if "-" in norm:
            candidates.append(norm.split("-", 1)[0].lower())
        candidates.append(norm.lower())
    candidates.append("en")

    for code in candidates:
        path = _TRANSLATIONS_DIR / f"{code}.json"
        if path.is_file():
            try:
                return json.loads(path.read_text(encoding="utf-8"))
            except Exception:  # noqa: BLE001
                continue
    return {}


# Preload English fallback at module import (executor context) to avoid blocking I/O
# inside the event loop. async_load_translations() refreshes this for hass.config.language.
_TRANSLATIONS_CACHE: dict = _load_translation_file("en")
_LOADED_LANG: str = "en"


async def async_load_translations(hass) -> None:
    """Load translations matching Home Assistant's configured language in an executor."""
    global _TRANSLATIONS_CACHE, _LOADED_LANG
    lang = getattr(getattr(hass, "config", None), "language", None) or "en"
    if lang == _LOADED_LANG and _TRANSLATIONS_CACHE:
        return
    data = await hass.async_add_executor_job(_load_translation_file, lang)
    if data:
        _TRANSLATIONS_CACHE = data
        _LOADED_LANG = lang


def _pl_translations() -> dict:
    return _TRANSLATIONS_CACHE


def pl_state_map(description) -> dict:
    tk = getattr(description, "translation_key", None)
    if not tk:
        return {}
    return _pl_translations().get("entity", {}).get("select", {}).get(str(tk), {}).get("state", {})


def get_readable_pl(description, value) -> str:
    v = str(get_readable(description, value))
    st = pl_state_map(description)
    for cand in (str(value), v):
        if cand in st:
            return str(st[cand])
    if st:
        merged: dict = {}
        sel = _pl_translations().get("entity", {}).get("select", {})
        for m in sel.values():
            if isinstance(m, dict):
                merged.update(m.get("state", {}))
        for cand in (str(value), v):
            if cand in merged:
                return str(merged[cand])
    return v
