import pytest
import uuid
from io import BytesIO
from httpx import AsyncClient

@pytest.mark.anyio
async def test_create_friend_missing_fields(async_client: AsyncClient):
    """
    Test 1: Creating a friend without required fields -> 422
    """

    data = {
        "profession_description": "Test description"
    }
    files = {
        "photo": ("test.jpg", BytesIO(b"fakedata"), "image/jpeg")
    }

    response = await async_client.post(
        "/friends",
        data=data,
        files=files
    )

    assert response.status_code == 422

@pytest.mark.anyio
async def test_create_and_list_friends(async_client: AsyncClient):
    """
    Test 2: Creating a friend with valid photo -> success
    Test 3: Listing friends returns the created records
    """

    fake_photo_bytes = BytesIO(b"this_is_fake_image_content")

    data = {
        "name": "Test Alice",
        "profession": "Pro Tester",
        "profession_description": "Finds all the bugs",
        "telegram_user_id": 123456789
    }
    files = {
        "photo": ('alice.jpg', fake_photo_bytes, 'image/jpeg')
    }

    create_response = await async_client.post(
        "/friends",
        data=data,
        files=files
    )

    assert create_response.status_code == 201

    created_data = create_response.json()

    assert created_data["name"] == 'Test Alice'
    assert created_data["profession"] == 'Pro Tester'
    assert "id" in created_data
    assert "photo_url" in created_data

    created_id = created_data["id"]

    list_response = await async_client.get("/friends")

    assert list_response.status_code == 200
    list_data = list_response.json()

    assert isinstance(list_data, list)
    assert len(list_data) == 1

    assert list_data[0]["id"] == created_id
    assert list_data[0]["name"] == 'Test Alice'

@pytest.mark.anyio
async def test_get_one_friend_not_found(async_client: AsyncClient):
    """Bonus test: checking for 404 on a non-existent friend."""
    random_id = uuid.uuid4()
    response = await async_client.get(f"/friends/{random_id}")

    assert response.status_code == 404
    assert response.json() == {"detail": "Friend not found"}