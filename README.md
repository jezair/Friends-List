## Level 1: Backend (FastAPI)

A REST API for managing friend profiles.

* **Database:** SQLite (`app.db`)
* **Storage:** Local file storage (`media/`)

### API Endpoints

* `POST /friends`
    * Creates a new friend.
    * Expects `multipart/form-data` with: `name`, `profession`, `telegram_user_id`, `photo` (file), and optional `profession_description`.
* `GET /friends`
    * Returns a list of *all* friends from *all* users.
* `GET /users/{telegram_id}/friends`
    * Returns a list of friends for a *specific* Telegram user ID.
* `GET /friends/{id}`
    * Returns a single friend by their UUID.
* `GET /media/{filename}`
    * Serves the static photo files.

## Level 2: Telegram Bot

A Telegram bot (`python-telegram-bot`) that provides a user interface for the API.

### Bot <-> Backend Interaction

1.  **Start (`/start`)**
    * Bot displays a main menu with keyboard buttons: "Add Friend 🤝" and "My Friends 📇".

2.  **Add Friend (`/addfriend` or Button)**
    * The bot starts a `ConversationHandler` (a state machine).
    * It asks for: 1. Photo -> 2. Name -> 3. Profession -> 4. Description.
    * The bot downloads the photo into memory (`BytesIO`).
    * It gets the user's `telegram_user_id` from the update.
    * It uses `httpx` to send a `POST /friends` request with all data (including the `telegram_user_id`) as `multipart/form-data`.

3.  **List Friends (`/list` or Button)**
    * The bot gets the user's `telegram_user_id`.
    * It sends a `GET /users/{telegram_id}/friends` request to the backend.
    * It formats the returned JSON list into an HTML message and sends it.

4.  **Get Friend (`/friend <id>`)**
    * The bot sends a `GET /friends/{id}` request to get the profile JSON.
    * It then uses the `photo_url` from the JSON to make a *second* request (e.g., `GET /media/photo.jpg`) to download the photo bytes.
    * It sends the **photo bytes** (not the URL) directly to the user with a formatted caption.
    * It then displays the main menu keyboard again.

## Local Setup & Running

You must run **two processes simultaneously** in two separate terminals.

1.  **Prepare Environment**
    * Create and activate a virtual environment:
        ```bash
        python -m .venv .venv
        source .venv/bin/activate  # macOS/Linux
        .venv\Scripts\activate   # Windows
        ```
    * Install dependencies:
        ```bash
        pip install -r requirements.txt
        ```

2.  **Create `.env` file**
    * Copy `.env.example` to `.env`.
    * Get a token from `@BotFather` in Telegram and add it to `TELEGRAM_BOT_TOKEN`.
    * Ensure `BACKEND_BASE_URL` is set to `http://localhost:8000`.

3.  **Terminal 1: Run Backend (FastAPI)**
    * (Make sure `app.db` is deleted if you are upgrading the model)
    ```bash
    uvicorn app.main:app --reload
    ```
    * *Backend is now running on `http://localhost:8000`.*
    * *API Docs: `http://localhost:8000/docs`.*

4.  **Terminal 2: Run Bot**
    ```bash
    python -m bot.main
    ```
    * *Bot is now polling for messages.*

5.  **Test**
    * Open Telegram and talk to your bot.
    * Use the "Add Friend" button.
    * Use the "My Friends" button.
    * Use the `/friend <id

## Level 3: Testing (Pytest) 

The project includes a set of `pytest` tests to verify the key functionality of the FastAPI backend. 

### Configuration 

The tests use a separate, isolated database `test.db`, which is created and deleted automatically.

1. Make sure you have installed all dependencies, including test dependencies: 
    ```bash 
    pip install -r requirements.txt 
    ``` 

### Running Tests From the project root directory (`friend_service/`), simply run the command:  
    ```bash 
    pytest
    ```

## Level 4: Docker 

Build and run the containers:

    ```bash 
    docker compose up --build
    ```