"""Tests that the chart data never reaches the recorder."""

from datetime import timedelta
from unittest.mock import MagicMock

from freezegun.api import FrozenDateTimeFactory
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.components.recorder.common import async_wait_recording_done

from homeassistant.components.recorder import Recorder
from homeassistant.components.recorder.history import get_significant_states
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from .conftest import NOW, setup_integration


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(async_setup_recorder_instance: None, enable_custom_integrations: None) -> None:
    """Override the conftest fixture so the recorder is set up before hass, as the recorder fixtures require."""


@pytest.mark.usefixtures("mock_client")
async def test_periods_not_recorded(
    recorder_mock: Recorder,
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """The schedule is in the state for the frontend, but not stored in the database."""
    freezer.move_to(NOW)
    await setup_integration(hass, mock_config_entry)
    assert "periods" in hass.states.get("sensor.amb_bellinzona_tariff").attributes
    await async_wait_recording_done(hass)

    states = await hass.async_add_executor_job(
        get_significant_states, hass, dt_util.utcnow() - timedelta(hours=1), None, ["sensor.amb_bellinzona_tariff"]
    )
    recorded = states["sensor.amb_bellinzona_tariff"]
    assert recorded
    assert all("periods" not in state.attributes for state in recorded)
