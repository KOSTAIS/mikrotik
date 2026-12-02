"""Binary sensors for the MikroTik Router (API) integration."""

from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import CONF_WAN_INTERFACE
from .coordinator import MikrotikConfigEntry, MikrotikCoordinator
from .entity import MikrotikEntity, MikrotikUpsEntity

PARALLEL_UPDATES = 0

# key is the "/system ups monitor" field; only fields the UPS reports are added
UPS_BINARY_SENSORS: tuple[BinarySensorEntityDescription, ...] = (
    BinarySensorEntityDescription(
        key="on-line",
        translation_key="ups_on_line",
        device_class=BinarySensorDeviceClass.POWER,
    ),
    BinarySensorEntityDescription(key="on-battery", translation_key="ups_on_battery"),
    BinarySensorEntityDescription(
        key="low-battery",
        translation_key="ups_low_battery",
        device_class=BinarySensorDeviceClass.BATTERY,
    ),
    BinarySensorEntityDescription(
        key="replace-battery",
        translation_key="ups_replace_battery",
        device_class=BinarySensorDeviceClass.PROBLEM,
    ),
    BinarySensorEntityDescription(
        key="overload",
        translation_key="ups_overload",
        device_class=BinarySensorDeviceClass.PROBLEM,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: MikrotikConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    if wan := entry.options.get(CONF_WAN_INTERFACE):
        async_add_entities([WanConnectedSensor(coordinator, wan)])

    known_ups: set[tuple[str, str]] = set()

    @callback
    def add_new_ups_sensors() -> None:
        new: list[UpsBinarySensor] = []
        for name, ups in coordinator.data.ups.items():
            for description in UPS_BINARY_SENSORS:
                if description.key in ups.monitor and (name, description.key) not in known_ups:
                    known_ups.add((name, description.key))
                    new.append(UpsBinarySensor(coordinator, name, description))
        if new:
            async_add_entities(new)

    add_new_ups_sensors()
    entry.async_on_unload(coordinator.async_add_listener(add_new_ups_sensors))


class WanConnectedSensor(MikrotikEntity, BinarySensorEntity):
    """WAN interface link is up."""

    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
    _attr_translation_key = "wan_connected"

    def __init__(self, coordinator: MikrotikCoordinator, interface: str) -> None:
        super().__init__(coordinator, "wan_connected")
        self._interface = interface

    @property
    def available(self) -> bool:
        return super().available and self._interface in self.coordinator.data.interfaces

    @property
    def is_on(self) -> bool:
        return self.coordinator.data.interfaces[self._interface].running


class UpsBinarySensor(MikrotikUpsEntity, BinarySensorEntity):
    """Yes/no flag from the UPS monitor."""

    def __init__(
        self,
        coordinator: MikrotikCoordinator,
        ups_name: str,
        description: BinarySensorEntityDescription,
    ) -> None:
        super().__init__(coordinator, ups_name, description.key)
        self.entity_description = description

    @property
    def is_on(self) -> bool:
        return bool(self.monitor.get(self.entity_description.key))
