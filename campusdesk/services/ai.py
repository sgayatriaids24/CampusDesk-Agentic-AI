"""Provider-independent AI interface and official Gemini adapter."""

from __future__ import annotations

import base64

class AIProviderError(RuntimeError):
    """Safe, provider-independent failure exposed to route code."""


class ProviderNotConfigured(AIProviderError):
    pass


class AIProvider:
    def generate(self, system_instruction: str, user_message: str, image: tuple[bytes, str] | None = None) -> str:
        raise NotImplementedError


class DisabledAIProvider(AIProvider):
    """Allows startup and non-AI routes without provider credentials."""

    def generate(self, system_instruction: str, user_message: str, image=None) -> str:
        raise ProviderNotConfigured("AI responses are unavailable until GEMINI_API_KEY is configured.")


class GeminiProvider(AIProvider):
    def __init__(self, api_key: str, model: str):
        self.api_key = api_key
        self.model = model
        self._client = None

    def generate(self, system_instruction: str, user_message: str, image=None) -> str:
        try:
            from google import genai

            if self._client is None:
                self._client = genai.Client(api_key=self.api_key)
            contents: list[dict[str, str]] = [{"type": "text", "text": user_message}]
            if image:
                image_bytes, mime_type = image
                contents.append({"type": "image", "data": base64.b64encode(image_bytes).decode("ascii"), "mime_type": mime_type})
            response = self._client.interactions.create(
                model=self.model,
                input=contents,
                system_instruction=system_instruction,
                store=False,
            )
            answer = response.output_text
            if not answer:
                raise AIProviderError("The AI provider returned an empty response.")
            return answer
        except AIProviderError:
            raise
        except Exception as error:
            # Never include provider exception strings; they can contain request material.
            raise AIProviderError("The AI provider could not complete the request.") from error

