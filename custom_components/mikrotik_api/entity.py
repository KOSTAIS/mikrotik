"""Base entity for the MikroTik Router (API) integration."""

from __future__ import annotations

from homeassistant.const import CONF_HOST
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import MikrotikCoordinator


class MikrotikEntity(CoordinatorEntity[MikrotikCoordinator]):
    """Entity attached to the router device."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: MikrotikCoordinator, key: str) -> None:
        super().__init__(coordinator)
        entry = coordinator.config_entry
        device_id = entry.unique_id or entry.entry_id
        info = coordinator.info
        self._attr_unique_id = f"{device_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, device_id)},
            name=info.identity,
            manufacturer="MikroTik",
            model=info.model,
            sw_version=info.version,
            serial_number=info.serial,
            configuration_url=f"http://{entry.data[CONF_HOST]}",
        )


class MikrotikUpsEntity(CoordinatorEntity[MikrotikCoordinator]):
    """Entity on a UPS device, attached to the router that monitors it."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: MikrotikCoordinator, ups_name: str, key: str) -> None:
        super().__init__(coordinator)
        entry = coordinator.config_entry
        router_id = entry.unique_id or entry.entry_id
        ups = coordinator.data.ups[ups_name]
        self._ups_name = ups_name
        self._key = key
        self._attr_unique_id = f"{router_id}_ups_{ups_name}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, f"{router_id}_ups_{ups_name}")},
            name=ups.model or f"UPS {ups_name}",
            model=ups.model,
            serial_number=ups.serial,
            via_device=(DOMAIN, router_id),
        )

    @property
    def monitor(self) -> dict:
        ups = self.coordinator.data.ups.get(self._ups_name)
        return ups.monitor if ups else {}

    @property
    def available(self) -> bool:
        return super().available and self._key in self.monitor
