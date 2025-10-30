import os
from openai import AsyncOpenAI, OpenAIError
from typing import Optional


LLM_PROVIDER = os.getenv("LLM_PROVIDER", "mock")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

if LLM_PROVIDER == "openai" and OPENAI_API_KEY:
    try:
        client = AsyncOpenAI(api_key=OPENAI_API_KEY)
        print("LLM Service: OpenAI provider is active.")
    except Exception as e:
        print(f"Failed to initialize OpenAI client: {e}")
        LLM_PROVIDER = "mock"
else:
    LLM_PROVIDER = "mock"

if LLM_PROVIDER == "mock":
    print("LLM Service: Mock provider is active. (Set LLM_PROVIDER='openai' and OPENAI_API_KEY to switch)")


def _build_prompt(profession: str, description: Optional[str], question: str) -> str:
    """
    Creates a secure and focused system prompt
    """
    system_message = (
        """You are given a profession and a description.
        Your task is to answer the user's questions *only* in the context of this profession.
        Be brief (2-3 sentences) and to the point. Do not invent anything that is not related to the profession"""
    )

    context = (
        f"Profession: {profession}\n"
        f"Description: {description or 'not provided'}\n\n"
        f"Questions: {question}"
    )


    return system_message, context


async def _get_openai_answer(system_message: str, user_prompt: str) -> str:
    """Receives a response from the real OpenAI API"""
    if not client:
        return "Error: OpenAI client not initialized"

    try:
        response = await client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": system_message},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.3,
            max_tokens=150
        )
        return response.choices[0].message.content
    except OpenAIError as e:
        print(f"OpenAI API error: {e}")
        return f"Error when accessing OpenAI: {e}"
    except Exception as e:
        print(f"Unexpected error: {e}")
        return "An unexpected AI error occurred."


async def _get_mock_answer(system_message: str, user_prompt: str) -> str:
    """Simulates AI response for testing"""
    import time
    time.sleep(2) # typing...
    return (
        f"[FAKE] Answer to the question '{user_prompt.splitlines()[-1].split(': ')[-1]}' "
        f"regarding the profession '{user_prompt.splitlines()[0].split(': ')[-1]}'. "
        f"\n\nThis profession is incredibly cool, and your friend will definitely become just as cool as his profession. I bet you anything."
    )



async def generate_answer(
        profession: str,
        description: Optional[str],
        question: str
) -> str:
    """
    Generates a response using the selected provider
    """
    system_message, user_prompt = _build_prompt(profession, description, question)

    if LLM_PROVIDER == "openai":
        return await _get_openai_answer(system_message, user_prompt)
    else:
        return await _get_mock_answer(system_message, user_prompt)