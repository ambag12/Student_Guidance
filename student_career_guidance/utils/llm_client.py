import os
from google.genai import Client
from dotenv import load_dotenv

# Load environment variables from .env
load_dotenv()

_client = None

def _get_client():
    """Initializes and returns the Gemini API client."""
    global _client
    if _client is None:
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key or api_key == "your_gemini_key_here":
            api_key = os.getenv("GOOGLE_API_KEY")
            
        if not api_key or api_key == "your_gemini_key_here":
             raise RuntimeError(
                "GEMINI_API_KEY is not set. "
                "Please add your Gemini API key to the .env file."
            )
        
        _client = Client(api_key=api_key)
    return _client


def get_llm_response(prompt: str, system_prompt: str = "") -> str:
    """
    Send a prompt to Gemini and return the text response.

    Args:
        prompt: The user prompt / question.
        system_prompt: Optional system-level instructions.

    Returns:
        The assistant's text reply.
    """
    client = _get_client()
    
    # Using gemini-1.5-flash for faster guidance
    config = {"system_instruction": system_prompt} if system_prompt else {}
    
    response = client.models.generate_content(
        # model="gemini-flash-latest",
        model="gemini-2.0-flash-lite",
        contents=prompt,
        config=config
    )
    return response.text.strip()
