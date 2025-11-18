import pytest
from httpx import AsyncClient
from io import BytesIO

pytestmark = pytest.mark.anyio(backend='asyncio')


@pytest.fixture
async def populate_friends(async_client: AsyncClient):
    """
    Creates 15 test friends in the database to check pagination
    """
    created_ids = []
    fake_photo = BytesIO(b"fake_img")

    for i in range(15):
        data = {
            "name": f"Friend_{i}",
            "profession": "Tester",
            "telegram_user_id": 100 + i
        }
        fake_photo.seek(0)

        response = await async_client.post(
            "/friends",
            data=data,
            files={"photo": ("img.jpg", fake_photo, "image/jpeg")}
        )
        assert response.status_code == 201
        created_ids.append(response.json()["id"])

    return created_ids


async def test_bva_limit_min(async_client: AsyncClient, populate_friends):
    """
    Limit value: limit = 1
    Expected: A list with a length of exactly 1
    """
    response = await async_client.get("/friends?limit=1")

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["name"] == "Friend_0"


async def test_bva_limit_max_exceeded(async_client: AsyncClient, populate_friends):
    """
    Limit value: limit = 100 (with 15 records available)
    Expected: Return all 15 records without errors
    """
    response = await async_client.get("/friends?limit=100")

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 15


async def test_bva_skip_min(async_client: AsyncClient, populate_friends):
    """
    Threshold value: skip = 0
    Expected: The first element of the list is Friend_0
    """
    response = await async_client.get("/friends?skip=0&limit=5")

    assert response.status_code == 200
    data = response.json()
    assert data[0]["name"] == "Friend_0"


async def test_bva_skip_max_boundary(async_client: AsyncClient, populate_friends):
    """
    Threshold: skip = 15 (when there are only 15 records)
    Expected: Empty list (we skipped everyone)
    """
    response = await async_client.get("/friends?skip=15&limit=10")

    assert response.status_code == 200
    data = response.json()
    assert data == []

    response_last = await async_client.get("/friends?skip=14&limit=10")
    data_last = response_last.json()
    assert len(data_last) == 1
    assert data_last[0]["name"] == "Friend_14"


async def test_bva_long_string_input(async_client: AsyncClient):
    """
    Limit: name with a length of 1000 characters
    Expected: Successful storage (SQLite processes TEXT dynamically)
    """
    long_name = "A" * 1000
    fake_photo = BytesIO(b"img")

    data = {
        "name": long_name,
        "profession": "Stress Tester",
        "telegram_user_id": 99999
    }

    response = await async_client.post(
        "/friends",
        data=data,
        files={"photo": ("img.jpg", fake_photo, "image/jpeg")}
    )

    assert response.status_code == 201
    assert response.json()["name"] == long_name