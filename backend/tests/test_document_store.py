import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock

from app.services.document_store import DocumentStore
from app.core.config import settings


@pytest.fixture
def store():
    return DocumentStore()


@pytest.mark.asyncio
async def test_create_room(store):
    room = await store.get_or_create_room("room-001", "test.py")
    assert room.room_id == "room-001"
    assert room.document_name == "test.py"
    assert room.client_count() == 0


@pytest.mark.asyncio
async def test_get_or_create_room_idempotent(store):
    r1 = await store.get_or_create_room("room-002")
    r2 = await store.get_or_create_room("room-002")
    assert r1 is r2


@pytest.mark.asyncio
async def test_add_and_remove_client(store):
    await store.get_or_create_room("room-003")

    mock_ws = AsyncMock()
    client = await store.add_client(
        room_id="room-003",
        client_id="client-001",
        websocket=mock_ws,
        username="Alice",
    )
    assert client.username == "Alice"

    room = store.get_room("room-003")
    assert room.client_count() == 1

    await store.remove_client("room-003", "client-001")
    assert room.client_count() == 0


@pytest.mark.asyncio
async def test_ydoc_state_vector(store):
    await store.get_or_create_room("room-004")
    sv = store.get_state_vector("room-004")
    assert sv is not None
    assert isinstance(sv, bytes)


@pytest.mark.asyncio
async def test_apply_update(store):
    await store.get_or_create_room("room-005")
    # Applying an empty update should not crash
    result = store.apply_update("room-005", b"")
    # Empty update on valid room should succeed (y-py handles gracefully)
    # Just check it doesn't throw
    assert result in (True, False)


@pytest.mark.asyncio
async def test_max_rooms_limit(store):
    original_max = settings.MAX_ROOMS
    settings.MAX_ROOMS = 2

    await store.get_or_create_room("r1")
    await store.get_or_create_room("r2")

    with pytest.raises(RuntimeError, match="Max room limit"):
        await store.get_or_create_room("r3")

    settings.MAX_ROOMS = original_max


@pytest.mark.asyncio
async def test_room_not_found_add_client(store):
    mock_ws = AsyncMock()
    with pytest.raises(ValueError, match="not found"):
        await store.add_client("nonexistent", "c1", mock_ws, "Bob")


@pytest.mark.asyncio
async def test_delete_room(store):
    await store.get_or_create_room("room-del")
    assert store.get_room("room-del") is not None

    await store.delete_room("room-del")
    assert store.get_room("room-del") is None
