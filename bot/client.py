import httpx
from typing import List, Dict, Optional, Any
from io import BytesIO


class FriendAPIClient:
    """
    Asynchronous client for interacting with the Friend List API
    """

    def __init__(self, base_url: str):
        self.client = httpx.AsyncClient(base_url=base_url)
        print(f"API Client initialized for: {base_url}")

    async def close(self):
        """Closes the HTTP client"""
        await self.client.aclose()

    async def get_friends(self) -> List[Dict[str, Any]]:
        """Gets the list of ALL friends (from all users)"""
        try:
            response = await self.client.get("/friends")
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            print(f"API Error [GET /friends]: {e}")
            return []
        except httpx.RequestError as e:
            print(f"Connection Error [GET /friends]: {e}")
            return []

    async def get_my_friends(self, telegram_user_id: int) -> List[Dict[str, Any]]:
        """Gets the list of friends for a specific user ID"""
        try:
            response = await self.client.get(f"/users/{telegram_user_id}/friends")
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            print(f"API Error [GET /users/{telegram_user_id}/friends]: {e}")
            return []
        except httpx.RequestError as e:
            print(f"Connection Error [GET /users/{telegram_user_id}/friends]: {e}")
            return []

    async def get_friend(self, friend_id: str) -> Optional[Dict[str, Any]]:
        """Gets a single friend by ID"""
        try:
            response = await self.client.get(f"/friends/{friend_id}")
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                return None
            print(f"API Error [GET /friends/{friend_id}]: {e}")
            return None
        except httpx.RequestError as e:
            print(f"Connection Error [GET /friends/{friend_id}]: {e}")
            return None

    async def create_friend(
            self,
            name: str,
            profession: str,
            photo_bytes: BytesIO,
            telegram_user_id: int,
            description: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Creates a new friend via multipart/form-data
        """
        data = {
            "name": name,
            "profession": profession,
            "telegram_user_id": telegram_user_id,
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
            print(f"API Error [POST /friends]: {e.response.text}")
            return None
        except httpx.RequestError as e:
            print(f"Connection Error [POST /friends]: {e}")
            return None

    async def get_photo_bytes(self, photo_path: str) -> Optional[BytesIO]:
        """
        Downloads the photo file from the backend by its path
        (e.g., /media/file.jpg) and returns it as BytesIO
        """
        try:
            response = await self.client.get(photo_path)
            response.raise_for_status()

            return BytesIO(response.content)
        except httpx.RequestError as e:
            print(f"Connection Error downloading photo {photo_path}: {e}")
            return None
        except httpx.HTTPStatusError as e:
            print(f"API Error downloading photo {photo_path}: {e}")
            return None

    async def ask_friend_question(
            self,
            friend_id: str,
            question: str
    ) -> Optional[Dict[str, Any]]:
        """
        Sends queries to the backend LLM endpoint
        """
        payload = {"question": question}
        try:
            response = await self.client.post(
                f"/friends/{friend_id}/ask",
                json=payload
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            print(f"Error API [POST /friends/{friend_id}/ask]: {e.response.text}")
            return None
        except httpx.RequestError as e:
            print(f"Connection error [POST /friends/{friend_id}/ask]: {e}")
            return None