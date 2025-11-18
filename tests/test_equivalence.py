import pytest
from io import BytesIO
from httpx import AsyncClient

pytestmark = pytest.mark.anyio(backend='asyncio')


def get_valid_payload():
    file_content = b"fake_image_bytes"
    return {
        "data": {
            "name": "Valid Name",
            "profession": "Valid Profession",
            "telegram_user_id": 123456789,
            "profession_description": "Optional desc"
        },
        "files": {
            "photo": ("test.jpg", BytesIO(file_content), "image/jpeg")
        }
    }


async def test_eq_class_valid_input(async_client: AsyncClient):
    """
    Class: All fields are valid
    Expectation: 201 Created
    """
    payload = get_valid_payload()

    response = await async_client.post(
        "/friends",
        data=payload["data"],
        files=payload["files"]
    )

    assert response.status_code == 201
    assert response.json()["name"] == "Valid Name"


async def test_eq_class_missing_name(async_client: AsyncClient):
    """
    Class: The ‘name’ field is missing (None)
    Expected: 422 Unprocessable Entity
    """
    payload = get_valid_payload()
    # Видаляємо обов'язкове поле
    del payload["data"]["name"]

    response = await async_client.post(
        "/friends",
        data=payload["data"],
        files=payload["files"]
    )

    assert response.status_code == 422
    errors = response.json()["detail"]
    assert any(err["loc"] == ["body", "name"] for err in errors)


async def test_eq_class_invalid_type_id(async_client: AsyncClient):
    """
    Class: ‘telegram_user_id’ is a string, not a number
    Expected: 422 Unprocessable Entity
    """
    payload = get_valid_payload()
    # Підставляємо рядок замість числа
    payload["data"]["telegram_user_id"] = "not-a-number"

    response = await async_client.post(
        "/friends",
        data=payload["data"],
        files=payload["files"]
    )

    assert response.status_code == 422
    errors = response.json()["detail"]
    assert any(err["loc"] == ["body", "telegram_user_id"] for err in errors)


async def test_eq_class_missing_photo(async_client: AsyncClient):
    """
    Class: The ‘photo’ field is missing
    Expectation: 422 Unprocessable Entity
    """
    payload = get_valid_payload()

    response = await async_client.post(
        "/friends",
        data=payload["data"],
        files={}
    )

    assert response.status_code == 422
    errors = response.json()["detail"]
    assert any(err["loc"] == ["body", "photo"] for err in errors)