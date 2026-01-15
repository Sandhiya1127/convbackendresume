import os
import time
import logging
from typing import Any, List, Optional

from langchain.llms.base import LLM
from langchain.schema import LLMResult, Generation

from azure.ai.inference import ChatCompletionsClient
from azure.ai.inference.models import SystemMessage, UserMessage
from azure.core.credentials import AzureKeyCredential
from azure.core.exceptions import HttpResponseError, ServiceRequestError, ServiceResponseError
from azure.core.pipeline.policies import RetryPolicy
from azure.core.pipeline.transport import RequestsTransport

logger = logging.getLogger(__name__)


class AzureInferenceLLM(LLM):
    """
    LangChain LLM wrapper for Azure AI Inference Chat Completions
    with bounded manual retries and explicit timeouts.
    """

    # === Core config ===
    # Use env names consistent with your logs; provide fallbacks.
    endpoint: str = (
        os.getenv("AZURE_AI_ENDPOINT")
        or os.getenv("AZURE_INFERENCE_ENDPOINT", "")
    )
    api_key: str = (
        os.getenv("AZURE_AI_KEY")
        or os.getenv("AZURE_INFERENCE_API_KEY", "")
    )
    api_version: str = os.getenv("AZURE_AI_API_VERSION", "2024-05-01-preview")
    model: str = (
        os.getenv("AZURE_AI_MODEL")
        or os.getenv("AZURE_INFERENCE_MODEL")
        or "Llama-4-Maverick-17B-128E-Instruct-FP8"
    )

    # === Generation params ===
    temperature: float = 0.1
    max_tokens: int = 1000
    top_p: float = 0.9
    presence_penalty: float = 0.0
    frequency_penalty: float = 0.0

    # === Networking / retries ===
    connect_timeout: int = 10
    read_timeout: int = 30
    max_retries: int = 3
    backoff_cap_seconds: int = 4  # cap exponential backoff

    # Lazy client cache
    _client_instance: Optional[ChatCompletionsClient] = None

    def _build_client(self) -> ChatCompletionsClient:
        if not self.endpoint or not self.api_key:
            raise ValueError(
                "AzureInferenceLLM requires AZURE_AI_ENDPOINT/AZURE_INFERENCE_ENDPOINT "
                "and AZURE_AI_KEY/AZURE_INFERENCE_API_KEY to be set."
            )

        # Disable SDK auto-retries to avoid giant sleeps on 429
        retry_policy = RetryPolicy(total=0)

        # Enforce reasonable timeouts
        transport = RequestsTransport(
            connection_timeout=self.connect_timeout,
            read_timeout=self.read_timeout,
        )

        client = ChatCompletionsClient(
            endpoint=self.endpoint,
            credential=AzureKeyCredential(self.api_key),
            api_version=self.api_version,
            retry_policy=retry_policy,
            transport=transport,
        )
        return client

    @property
    def _client(self) -> ChatCompletionsClient:
        if self._client_instance is None:
            self._client_instance = self._build_client()
        return self._client_instance

    def _postprocess_with_stop(self, text: str, stop: Optional[List[str]]) -> str:
        if not stop or not text:
            return text
        cut = len(text)
        for s in stop:
            idx = text.find(s)
            if idx != -1:
                cut = min(cut, idx)
        return text[:cut]

    def _call(self, prompt: str, stop: Optional[List[str]] = None, **kwargs: Any) -> str:
        system_prompt = kwargs.get("system_prompt", "You are a helpful SQL assistant.")

        messages = [
            SystemMessage(content=system_prompt),
            UserMessage(content=prompt),
        ]

        params = {
            "messages": messages,
            "max_tokens": kwargs.get("max_tokens", self.max_tokens),
            "temperature": kwargs.get("temperature", self.temperature),
            "top_p": kwargs.get("top_p", self.top_p),
            "presence_penalty": kwargs.get("presence_penalty", self.presence_penalty),
            "frequency_penalty": kwargs.get("frequency_penalty", self.frequency_penalty),
            "model": kwargs.get("model", self.model),
        }
        if stop:
            params["stop"] = stop

        last_err: Optional[Exception] = None

        for attempt in range(1, self.max_retries + 1):
            try:
                resp = self._client.complete(**params)  # type: ignore[arg-type]
                choice = resp.choices[0]
                text = getattr(choice.message, "content", None) or getattr(choice, "text", "") or ""
                text = text.strip()
                return self._postprocess_with_stop(text, stop)

            except HttpResponseError as e:
                # Status code and retry-after (if present)
                status = getattr(e, "status_code", None)
                retry_after = None
                try:
                    retry_after = getattr(e, "response", None) and e.response.headers.get("retry-after")
                except Exception:
                    pass

                logger.warning(f"Azure Inference HTTP error (status={status}, retry-after={retry_after}): {e}")

                if status == 429 and attempt < self.max_retries:
                    # Short, bounded backoff. Ignore massive server retry-after.
                    sleep_s = min(2 ** (attempt - 1), self.backoff_cap_seconds)
                    logger.info(f"Rate-limited (429). Retrying in {sleep_s}s (attempt {attempt}/{self.max_retries})...")
                    time.sleep(sleep_s)
                    continue

                last_err = e
                break  # non-retryable or retries exhausted

            except (ServiceRequestError, ServiceResponseError, TimeoutError) as e:
                logger.warning(f"Azure Inference transient error: {e}")
                if attempt < self.max_retries:
                    sleep_s = min(2 ** (attempt - 1), self.backoff_cap_seconds)
                    time.sleep(sleep_s)
                    continue
                last_err = e
                break

            except Exception as e:
                logger.error(f"Azure Inference unexpected error: {e}")
                if attempt < self.max_retries:
                    time.sleep(1)
                    continue
                last_err = e
                break

        # Fallback text; let callers optionally inspect logs for details.
        if isinstance(last_err, HttpResponseError) and getattr(last_err, "status_code", None) == 429:
            return "Azure rate limit hit. Please try again shortly."
        return "I'm having trouble processing your request at the moment."

    @property
    def _llm_type(self) -> str:
        return "azure-ai-inference"

    def generate(
        self,
        prompts: List[str],
        stop: Optional[List[str]] = None,
        callbacks: Optional[Any] = None,
        **kwargs: Any,
    ) -> LLMResult:
        generations = [Generation(text=self._call(prompt, stop=stop, **kwargs)) for prompt in prompts]
        return LLMResult(generations=[generations])


def get_llama_maverick_llm() -> AzureInferenceLLM:
    """Factory to match your existing usage."""
    return AzureInferenceLLM()
