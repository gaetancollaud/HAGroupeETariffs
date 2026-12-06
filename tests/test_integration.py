"""End to end: config flow -> setup -> sensor values from a mocked API."""

from datetime import datetime

import pytest
from pytest_homeassistant_custom_component.common import async_fire_time_changed

from homeassistant.config_entries import SOURCE_USER
from homeassistant.data_entry_flow import FlowResultType

from custom_components.groupe_e_tariffs.api import BASE_URL
from custom_components.groupe_e_tariffs.const import DOMAIN


def slot(start, end, **prices):
    return {
        "start_timestamp": start,
        "end_timestamp": end,
        **{k: [{"unit": "CHF_kWh", "value": v}] for k, v in prices.items()},
    }


PAYLOAD = {
    "publication_timestamp": "2026-12-05T14:47:33+01:00",
    "prices": [
        # Out of order, and in the spec's UTC / 7-decimal format, to check parsing + sorting.
        slot("2026-12-06T11:15:00.0000000+00:00", "2026-12-06T11:30:00.0000000+00:00", integrated=-0.05, grid=0.01),
        slot("2026-12-06T12:00:00+01:00", "2026-12-06T12:15:00+01:00", integrated=0.187, grid=0.07),
    ],
}


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    yield


@pytest.mark.freeze_time("2026-12-06T11:05:00+00:00")  # 12:05 in Zurich
async def test_flow_setup_and_sensors(hass, aioclient_mock, freezer):
    await hass.config.async_set_time_zone("Europe/Zurich")
    aioclient_mock.get(BASE_URL, json=PAYLOAD)

    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"tariff": "vario"})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()

    price = hass.states.get("sensor.groupe_e_vario_price")
    assert price.state == "0.187"
    assert price.attributes["unit_of_measurement"] == "CHF/kWh"
    assert [p["value"] for p in price.attributes["prices"]] == [0.187, -0.05]
    assert price.attributes["prices"][1]["start"] == "2026-12-06T12:15:00+01:00"  # UTC input, local output
    assert hass.states.get("sensor.groupe_e_vario_grid_price").state == "0.07"
    assert hass.states.get("sensor.groupe_e_vario_feed_in_price").state == "unavailable"

    # Next quarter hour: state follows the slot without a new API call.
    calls = aioclient_mock.call_count
    now = datetime.fromisoformat("2026-12-06T11:15:00+00:00")
    freezer.move_to(now)
    async_fire_time_changed(hass, now)
    await hass.async_block_till_done()
    assert hass.states.get("sensor.groupe_e_vario_price").state == "-0.05"
    assert aioclient_mock.call_count == calls

    # Same tariff twice is refused.
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"tariff": "vario"})
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"
