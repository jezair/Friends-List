import httpx
from typing import List, Dict, Optional, Any
from io import BytesIO

class FriendAPIClient:
    """
    Асинхронний клієнт для взаємодії з Friend List API
    """
    def __init__(self, base_url: str):
        self.client = httpx.AsyncClient(base_url=base_url)
        print(f"API Client ініціалізовано для: {base_url}")

    async def close(self):
        """Закриває HTTP-клієнт"""
        await self.client.aclose()

    async def get_friends(self) -> List[Dict[str, Any]]:
        """Отримує список всіх друзів"""
        try:
            response = await self.client.get("/friends")
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            print(f"Помилка API [GET /friends]: {e}")
            return []
        except httpx.RequestError as e:
            print(f"Помилка з'єднання [GET /friends]: {e}")
            return []

    async def get_friend(self, friend_id: str) -> Optional[Dict[str, Any]]:
        """Отримує одного друга за ID"""
        try:
            response = await self.client.get(f"/friends/{friend_id}")
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                return None
            print(f"Помилка API [GET /friends/{friend_id}]: {e}")
            return None
        except httpx.RequestError as e:
            print(f"Помилка з'єднання [GET /friends/{friend_id}]: {e}")
            return None

    async def create_friend(
        self,
        name: str,
        profession: str,
        photo_bytes: BytesIO,
        description: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Створює нового друга через multipart/form-data
        """
        data = {
            "name": name,
            "profession": profession,
        }
        if description:
            data["profession_description"] = description

        files = {
            "photo": ("photo.jpg", photo_bytes, "image/jpeg")
        }

        try:
            response = await self.client.post("/friends", data=data, files=files)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            print(f"Помилка API [POST /friends]: {e.response.text}")
            return None
        except httpx.RequestError as e:
            print(f"Помилка з'єднання [POST /friends]: {e}")
            return None