import json
import os
import re
from typing import Any, Dict, List, Optional, Type, TypeVar
import httpx
from dotenv import load_dotenv
from pydantic import BaseModel

try:
    from google import genai
    from google.genai import types as genai_types
except Exception:  # pragma: no cover - optional when running pure symbolic services
    genai = None
    genai_types = None

load_dotenv()

T = TypeVar("T", bound=BaseModel)


class LLMClient:
    """
    Configurable LLM client supporting Gemini and OpenAI-compatible providers.
    Gracefully reports unavailable when no API key is configured so agents can
    fall back to deterministic pedagogical strategies.
    """

    def __init__(
        self,
        provider_env: str = "GUIDE_LLM_PROVIDER",
        model_env: str = "GUIDE_LLM_MODEL",
        api_key_env: str = "GUIDE_API_KEY",
        base_url_env: str = "GUIDE_BASE_URL",
        default_model: str = "gemini-2.5-flash",
    ):
        self.provider = (
            os.getenv(provider_env) or os.getenv("LLM_PROVIDER") or "gemini"
        ).strip().lower()
        self.model = (
            os.getenv(model_env) or os.getenv("LLM_MODEL") or default_model
        ).strip()
        self.api_key_env = api_key_env
        self.base_url = (
            os.getenv(base_url_env) or os.getenv("LLM_BASE_URL") or ""
        ).strip().rstrip("/")
        self._gemini_client = None

    def get_api_key(self) -> Optional[str]:
        explicit = (os.getenv(self.api_key_env) or "").strip()
        if explicit:
            return explicit
        generic = (os.getenv("LLM_API_KEY") or "").strip()
        if generic:
            return generic
        if self.provider == "gemini":
            return (os.getenv("GEMINI_API_KEY") or "").strip() or None
        return None

    def is_configured(self) -> bool:
        return bool(self.get_api_key())

    def _get_gemini_client(self, api_key: str):
        if genai is None:
            raise RuntimeError("Pacote google-genai não instalado neste microserviço.")
        if self._gemini_client is None:
            self._gemini_client = genai.Client(api_key=api_key)
        return self._gemini_client

    async def generate_chat(
        self,
        system_instruction: str,
        user_message: str,
        history: Optional[List[Dict[str, str]]] = None,
        temperature: float = 0.4,
    ) -> str:
        api_key = self.get_api_key()
        if not api_key:
            raise RuntimeError("Chave de API LLM não configurada.")

        clean_history = history or []

        if self.provider == "openai_compatible":
            return await self._call_openai_chat(
                api_key=api_key,
                system_instruction=system_instruction,
                history=clean_history,
                user_message=user_message,
                temperature=temperature,
            )

        return self._call_gemini_chat(
            api_key=api_key,
            system_instruction=system_instruction,
            history=clean_history,
            user_message=user_message,
            temperature=temperature,
        )

    async def generate_structured(
        self,
        prompt: str,
        schema: Type[T],
        system_instruction: Optional[str] = None,
        temperature: float = 0.3,
    ) -> T:
        api_key = self.get_api_key()
        if not api_key:
            raise RuntimeError("Chave de API LLM não configurada.")

        if self.provider == "openai_compatible":
            json_instruction = (
                (system_instruction or "")
                + "\nResponda APENAS com JSON válido seguindo exatamente este JSON Schema:\n"
                + json.dumps(schema.model_json_schema(), ensure_ascii=False)
            ).strip()
            raw = await self._call_openai_chat(
                api_key=api_key,
                system_instruction=json_instruction,
                history=[],
                user_message=prompt,
                temperature=temperature,
                json_mode=True,
            )
            cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip(), flags=re.IGNORECASE)
            return schema.model_validate_json(cleaned)

        client = self._get_gemini_client(api_key)
        config: Dict[str, Any] = {
            "response_mime_type": "application/json",
            "response_json_schema": schema.model_json_schema(),
            "temperature": temperature,
        }
        if system_instruction:
            config["system_instruction"] = system_instruction

        response = client.models.generate_content(
            model=self.model,
            contents=prompt,
            config=config,
        )
        return schema.model_validate_json(response.text)

    def _call_gemini_chat(
        self,
        api_key: str,
        system_instruction: str,
        history: List[Dict[str, str]],
        user_message: str,
        temperature: float,
    ) -> str:
        client = self._get_gemini_client(api_key)
        contents = []
        for msg in history:
            role = "user" if msg.get("role") == "user" else "model"
            contents.append(
                genai_types.Content(
                    role=role,
                    parts=[genai_types.Part.from_text(text=msg.get("content", ""))],
                )
            )
        contents.append(
            genai_types.Content(
                role="user",
                parts=[genai_types.Part.from_text(text=user_message)],
            )
        )
        response = client.models.generate_content(
            model=self.model,
            contents=contents,
            config=genai_types.GenerateContentConfig(
                system_instruction=system_instruction,
                temperature=temperature,
            ),
        )
        return (response.text or "").strip()

    async def _call_openai_chat(
        self,
        api_key: str,
        system_instruction: str,
        history: List[Dict[str, str]],
        user_message: str,
        temperature: float,
        json_mode: bool = False,
    ) -> str:
        base_url = self.base_url or "https://api.openai.com/v1"
        url = f"{base_url}/chat/completions"

        messages = [{"role": "system", "content": system_instruction}]
        messages.extend(history)
        messages.append({"role": "user", "content": user_message})

        body: Dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
        }
        if json_mode:
            body["response_format"] = {"type": "json_object"}

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        }
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(url, json=body, headers=headers)
            resp.raise_for_status()
            data = resp.json()
            choices = data.get("choices") or []
            if choices and isinstance(choices[0], dict):
                return str((choices[0].get("message") or {}).get("content", "")).strip()
        return ""
