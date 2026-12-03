"""Device registry use without the APIs Home Assistant 2026.12 reports as deprecated."""

from custom_components.bosch.const import DOMAIN


def test_device_info_built_without_item_assignment() -> None:
    """The device info gets the gateway link when it is created (no `device_info[...] =`)."""
    from types import SimpleNamespace

    from homeassistant.helpers.device_registry import DeviceInfo

    from custom_components.bosch.bosch_entity import BoschEntity

    entity = BoschEntity.__new__(BoschEntity)
    entity._bosch_object = SimpleNamespace(parent_id=None, name="hc1")
    entity._gateway = SimpleNamespace(device_model="Gw", device_type="EasyControl", firmware="1.0")
    entity._uuid = "123456789"
    entity._domain_name = "Heizkreise"
    entity._name_prefix = ""
    entity._attr_name = "hc1"
    entity.coordinator = SimpleNamespace(gateway_device_id="gateway-device-id")

    def no_setitem(self, key, value):  # noqa: ARG001
        raise AssertionError(f"device_info[{key!r}] set after creation")

    original = getattr(DeviceInfo, "__setitem__", None)
    try:
        DeviceInfo.__setitem__ = no_setitem
    except TypeError:  # older Home Assistant: DeviceInfo is a TypedDict (a dict)
        original = None
    try:
        info = entity.device_info
    finally:
        if original is not None:
            DeviceInfo.__setitem__ = original
    value = info["via_device_id"] if isinstance(info, dict) else info.via_device_id
    assert value == "gateway-device-id"


def test_find_gateway_entry_uses_the_single_config_entry() -> None:
    """Services find the gateway through `config_entry_id`, not the deprecated `config_entries`."""
    from types import SimpleNamespace
    from unittest.mock import patch

    from custom_components.bosch import services

    class Device:
        config_entry_id = "entry-1"

        @property
        def config_entries(self):
            raise AssertionError("deprecated DeviceEntry.config_entries read")

    entry = SimpleNamespace(entry_id="entry-1", domain=DOMAIN)
    gateway = SimpleNamespace(device_id="entry-1")
    hass = SimpleNamespace(
        config_entries=SimpleNamespace(async_get_entry=lambda eid: entry if eid == "entry-1" else None),
        data={DOMAIN: {"x": {services.BOSCH_GATEWAY_ENTRY: gateway}}},
    )
    registry = SimpleNamespace(async_get=lambda device_id: Device())
    with patch.object(services.dr, "async_get", return_value=registry):
        assert services.find_gateway_entry(hass, ["device-1"]) == [gateway]
