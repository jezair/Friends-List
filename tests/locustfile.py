import random
from io import BytesIO
from locust import HttpUser, task, between


class FriendServiceUser(HttpUser):
    wait_time = between(1, 3)

    @task(3)
    def get_all_friends(self):
        """Scenario: User views friends list"""
        self.client.get("/friends", name="/friends (List)")

    @task(1)
    def create_friend(self):
        """Scenario: User adds a new friend"""
        unique_id = random.randint(1, 1000000)

        fake_photo = BytesIO(b"fake_image_bytes_for_load_testing")

        data = {
            "name": f"LoadUser_{unique_id}",
            "profession": "Load Tester",
            "profession_description": "Testing with Locust",
            "telegram_user_id": 999999
        }

        files = {
            "photo": ("avatar.jpg", fake_photo, "image/jpeg")
        }

        self.client.post("/friends", data=data, files=files, name="/friends (Create)")

    @task(1)
    def get_specific_friend(self):
        """Scenario: Getting a non-existent friend (404 check)"""
        random_uuid = "00000000-0000-0000-0000-000000000000"
        with self.client.get(f"/friends/{random_uuid}", catch_response=True, name="/friends/{id} (404)") as response:
            if response.status_code == 404:
                response.success()