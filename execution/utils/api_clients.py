"""
API Clients for SlideForge
==========================
Centralised initialisation of all external API clients.
These suppliers feed resources INTO the build engine.
"""

import os
from typing import Optional
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class APIClients:
    """
    Singleton-style container for all API clients.
    Lazy-loads clients on first access.
    """

    _instance = None
    _anthropic = None
    _openai = None
    _gemini = None
    _perplexity_key = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    @property
    def anthropic(self):
        """Claude API client for content generation and NLP."""
        if self._anthropic is None:
            try:
                import anthropic
                api_key = os.getenv("ANTHROPIC_API_KEY")
                if api_key:
                    self._anthropic = anthropic.Anthropic(api_key=api_key)
                else:
                    print("[APIClients] Warning: ANTHROPIC_API_KEY not set")
            except ImportError:
                print("[APIClients] Warning: anthropic package not installed")
        return self._anthropic

    @property
    def openai(self):
        """OpenAI client for Whisper (voice) and DALL-E (images)."""
        if self._openai is None:
            try:
                import openai
                api_key = os.getenv("OPENAI_API_KEY")
                if api_key:
                    self._openai = openai.OpenAI(api_key=api_key)
                else:
                    print("[APIClients] Warning: OPENAI_API_KEY not set")
            except ImportError:
                print("[APIClients] Warning: openai package not installed")
        return self._openai

    @property
    def gemini(self):
        """Google Gemini client for multimodal analysis and image generation."""
        if self._gemini is None:
            try:
                import google.generativeai as genai
                api_key = os.getenv("GOOGLE_API_KEY") or os.getenv("GOOGLE_GEMINI_API_KEY")
                if api_key:
                    genai.configure(api_key=api_key)
                    self._gemini = genai
                else:
                    print("[APIClients] Warning: GOOGLE_GEMINI_API_KEY not set")
            except ImportError:
                print("[APIClients] Warning: google-generativeai package not installed")
        return self._gemini

    @property
    def perplexity_api_key(self) -> Optional[str]:
        """Perplexity API key for curriculum research."""
        if self._perplexity_key is None:
            self._perplexity_key = os.getenv("PERPLEXITY_API_KEY")
            if not self._perplexity_key:
                print("[APIClients] Warning: PERPLEXITY_API_KEY not set")
        return self._perplexity_key


# Global instance
clients = APIClients()


async def call_claude(
    prompt: str,
    system: str = "You are a helpful assistant for teachers.",
    model: str = "claude-sonnet-4-20250514",
    max_tokens: int = 4096
) -> Optional[str]:
    """
    Make a synchronous call to Claude API.

    Args:
        prompt: User prompt
        system: System prompt
        model: Model ID
        max_tokens: Maximum response tokens

    Returns:
        Response text or None if failed
    """
    client = clients.anthropic
    if not client:
        return None

    try:
        response = client.messages.create(
            model=model,
            max_tokens=max_tokens,
            system=system,
            messages=[{"role": "user", "content": prompt}]
        )
        return response.content[0].text
    except Exception as e:
        print(f"[Claude API] Error: {e}")
        return None


async def call_perplexity(
    query: str,
    model: str = "llama-3.1-sonar-large-128k-online"
) -> Optional[str]:
    """
    Make a call to Perplexity API for curriculum research.

    Args:
        query: Search/research query
        model: Perplexity model ID

    Returns:
        Response text with citations or None if failed
    """
    import httpx

    api_key = clients.perplexity_api_key
    if not api_key:
        return None

    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "https://api.perplexity.ai/chat/completions",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": model,
                    "messages": [
                        {
                            "role": "system",
                            "content": "You are a UK primary education curriculum expert. Provide accurate, cited information about lesson content, learning objectives, and scheme of work details."
                        },
                        {"role": "user", "content": query}
                    ]
                },
                timeout=30.0
            )
            response.raise_for_status()
            data = response.json()
            return data["choices"][0]["message"]["content"]
    except Exception as e:
        print(f"[Perplexity API] Error: {e}")
        return None


async def transcribe_audio(audio_path: str) -> Optional[str]:
    """
    Transcribe audio using OpenAI Whisper.

    Args:
        audio_path: Path to audio file

    Returns:
        Transcribed text or None if failed
    """
    client = clients.openai
    if not client:
        return None

    try:
        with open(audio_path, "rb") as audio_file:
            transcript = client.audio.transcriptions.create(
                model="whisper-1",
                file=audio_file,
                language="en"
            )
        return transcript.text
    except Exception as e:
        print(f"[Whisper API] Error: {e}")
        return None


async def generate_image(
    prompt: str,
    style: str = "educational illustration, clean, simple, child-friendly"
) -> Optional[str]:
    """
    Generate an image using Gemini (preferred) or DALL-E (fallback).

    Args:
        prompt: Image description
        style: Style modifiers

    Returns:
        Path to saved image or None if failed
    """
    # Try Gemini first
    gemini = clients.gemini
    if gemini:
        try:
            model = gemini.GenerativeModel("gemini-2.0-flash-exp")
            full_prompt = f"{prompt}. Style: {style}"
            # Note: Gemini image generation requires different approach
            # This is a placeholder - actual implementation depends on Gemini's image API
            pass
        except Exception as e:
            print(f"[Gemini Image] Error: {e}")

    # Fallback to DALL-E
    openai_client = clients.openai
    if openai_client:
        try:
            response = openai_client.images.generate(
                model="dall-e-3",
                prompt=f"{prompt}. {style}",
                size="1024x1024",
                quality="standard",
                n=1
            )
            return response.data[0].url
        except Exception as e:
            print(f"[DALL-E] Error: {e}")

    return None


async def analyse_image(image_path: str, prompt: str) -> Optional[str]:
    """
    Analyse an image using Gemini multimodal.

    Args:
        image_path: Path to image file
        prompt: Analysis prompt

    Returns:
        Analysis text or None if failed
    """
    gemini = clients.gemini
    if not gemini:
        return None

    try:
        import PIL.Image
        img = PIL.Image.open(image_path)
        model = gemini.GenerativeModel("gemini-2.0-flash-exp")
        response = model.generate_content([prompt, img])
        return response.text
    except Exception as e:
        print(f"[Gemini Analysis] Error: {e}")
        return None
