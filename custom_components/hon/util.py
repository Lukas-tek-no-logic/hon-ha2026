import json
from pathlib import Path

import logging
from contextlib import suppress

from .typedefs import HonEntityDescription, HonOptionEntityDescription, T

_LOGGER = logging.getLogger(__name__)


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


# Load once at module import (executor context) — reading inside the event loop
# triggers HA blocking-call RuntimeError on some calls (random 500s on select_option).
try:
    _PL_CACHE: dict = json.loads(
        (Path(__file__).parent / "translations" / "pl.json").read_text(encoding="utf-8")
    )
except Exception:  # noqa: BLE001
    _PL_CACHE = {}


def _pl_translations() -> dict:
    return _PL_CACHE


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
