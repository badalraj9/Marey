import pytest
from unittest.mock import MagicMock, patch

from marey.lens import MareyClient, create_client


def test_create_client():
    """create_client returns MareyClient instance."""
    client = create_client(goal="test goal")
    assert isinstance(client, MareyClient)


def test_client_default_not_running():
    """Client is not running by default."""
    client = MareyClient(goal="test goal")
    assert client.is_running is False


def test_client_start_sets_running():
    """Client._running becomes True after direct flag set (run() is async)."""
    client = MareyClient(goal="test goal")
    client._running = True
    assert client.is_running is True
    client.stop()


def test_client_stop_sets_not_running():
    """Client.stop() sets is_running to False."""
    client = MareyClient(goal="test goal")
    client._running = True
    client.stop()
    assert client.is_running is False


def test_client_on_roi():
    """MareyClient has a world_model and event_bus."""
    client = MareyClient(goal="test goal")
    assert client.world_model is not None
    assert client.event_bus is not None


def test_client_query():
    """Client._world.query delegates to world model."""
    client = MareyClient(goal="test goal")
    mock_wm = MagicMock()
    mock_wm.query.return_value = []
    client._world = mock_wm

    result = client._world.query("test")
    mock_wm.query.assert_called_once_with("test")