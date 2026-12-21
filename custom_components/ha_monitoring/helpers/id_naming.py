"""Helpers for checking entity IDs against Home Assistant's current naming rules."""

from collections.abc import Sequence
from fnmatch import fnmatch
from typing import Protocol, cast

from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar, entity_registry as er
from homeassistant.helpers.area_registry import AreaRegistry
from homeassistant.helpers.entity_registry import (
    EntityNamePart,
    EntityRegistry,
    RegistryEntry,
)

from ..const import MAX_SENSOR_LIST_ITEMS
from ..types import IdNamingData


class _EntityRegistryAPI(Protocol):
    """Typed view of the entity registry ID regeneration method."""

    def async_regenerate_entity_id(
        self,
        entry: RegistryEntry,
        *,
        reserved_entity_ids: set[str] | None = None,
    ) -> str: ...


# Home Assistant 2026.11 default when EntityRegistrySettings.entity_id_parts is None.
_DEFAULT_ENTITY_ID_PARTS = (
    EntityNamePart.AREA,
    EntityNamePart.PARENT_DEVICE,
    EntityNamePart.DEVICE,
    EntityNamePart.ENTITY,
)


def get_entity_id_format(registry: EntityRegistry) -> str:
    """Return the effective entity ID format configured in Home Assistant."""
    parts = registry.settings.entity_id_parts
    if parts is None:
        parts = _DEFAULT_ENTITY_ID_PARTS
    return " > ".join(part.value for part in parts)


def get_id_naming_issues(
    hass: HomeAssistant,
    registry: EntityRegistry,
    *,
    excluded_entities: Sequence[str],
    excluded_domains: Sequence[str],
    excluded_globs: Sequence[str],
) -> tuple[list[IdNamingData], int, int]:
    """Return enabled registry entries whose IDs differ from HA's generated IDs.

    Home Assistant's registry generator is the source of truth. The reserved set
    mirrors the ordering used by the entity registry UI when generating several IDs.
    """
    excluded_entity_ids = set(excluded_entities)
    excluded_domain_names = set(excluded_domains)
    excluded_patterns = tuple(
        pattern.lower().strip() for pattern in excluded_globs if pattern.strip()
    )

    area_registry: AreaRegistry | None = None
    area_names: dict[str, str] = {}
    reserved_entity_ids: set[str] = set()
    issues: list[IdNamingData] = []
    total = 0
    checked = 0

    for entry in sorted(registry.entities.values(), key=lambda item: item.entity_id):
        if entry.disabled:
            continue

        if entry.entity_id in excluded_entity_ids or entry.domain in excluded_domain_names:
            continue

        if excluded_patterns:
            names_to_check = (
                entry.entity_id.lower(),
                (entry.name or "").lower(),
            )
            if any(
                fnmatch(value, pattern) for value in names_to_check for pattern in excluded_patterns
            ):
                continue

            state = hass.states.get(entry.entity_id)
            friendly_name = (
                str(state.attributes.get("friendly_name", "")) if state is not None else ""
            )
            if any(fnmatch(friendly_name.lower(), pattern) for pattern in excluded_patterns):
                continue

        checked += 1
        regenerate_entity_id = cast(_EntityRegistryAPI, registry).async_regenerate_entity_id
        expected_entity_id = regenerate_entity_id(
            entry,
            reserved_entity_ids=reserved_entity_ids,
        )
        reserved_entity_ids.add(expected_entity_id)

        if entry.entity_id != expected_entity_id:
            total += 1
            if len(issues) < MAX_SENSOR_LIST_ITEMS:
                area_name: str | None = None
                area_id = er.async_get_effective_area_id(hass, entry)
                if area_id is not None:
                    if area_id not in area_names:
                        if area_registry is None:
                            area_registry = ar.async_get(hass)
                        area = area_registry.async_get_area(area_id)
                        area_names[area_id] = area.name if area is not None else ""
                    area_name = area_names[area_id] or None

                issues.append(
                    {
                        "entity_id": entry.entity_id,
                        "expected_entity_id": expected_entity_id,
                        "area": area_name,
                    }
                )

    return issues, checked, total
