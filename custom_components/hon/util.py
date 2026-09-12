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


_PL_CACHE: dict | None = None


def _pl_translations() -> dict:
    global _PL_CACHE
    if _PL_CACHE is None:
        import json
        from pathlib import Path
        try:
            _PL_CACHE = json.loads(
                (Path(__file__).parent / "translations" / "pl.json").read_text(encoding="utf-8")
            )
        except Exception:
            _PL_CACHE = {}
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
