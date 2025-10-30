# Сервіс "Список Друзів" - Рівень 1: Бекенд

Цей проєкт реалізує базовий REST API на FastAPI для керування списком друзів та завантаження їхніх фото профілю

Дані зберігаються у локальній базі даних SQLite (`app.db`)
Завантажені зображення зберігаються у директорії `media/`

## Встановлення

1.  **Склонуйте репозиторій:**
    ```bash
    # Створіть директорію проєкту
    mkdir Friends-List
    cd Friends-List
    ```

2.  **Створіть та активуйте віртуальне оточення:**
    ```bash
    python -m venv venv
    source venv/bin/activate  # macOS/Linux
    venv\Scripts\activate   # Windows
    ```

3.  **Встановіть залежності:**
    ```bash
    pip install -r requirements.txt
    ```

## Запуск

Перебуваючи у кореневій директорії (`friend_service/`), запустіть Uvicorn:

```bash
uvicorn app.main:app --reload

