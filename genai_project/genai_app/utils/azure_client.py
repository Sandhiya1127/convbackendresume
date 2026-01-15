import os
from azure.ai.inference import ChatCompletionsClient
from azure.core.credentials import AzureKeyCredential
from azure.core.pipeline.policies import RetryPolicy
from azure.core.pipeline.transport import RequestsTransport

# Read envs and normalize endpoint
AZURE_ENDPOINT = (os.getenv("AZURE_INFERENCE_ENDPOINT", "") or "").rstrip("/")
if AZURE_ENDPOINT and not AZURE_ENDPOINT.endswith("/models"):
    AZURE_ENDPOINT = f"{AZURE_ENDPOINT}/models"

AZURE_API_KEY = os.getenv("AZURE_INFERENCE_API_KEY", "")
AZURE_API_VER = os.getenv("AZURE_API_VERSION", "2024-05-01-preview")
AZURE_MODEL   = os.getenv("AZURE_INFERENCE_MODEL", "Llama-4-Maverick-17B-128E-Instruct-FP8")

# Short hard timeouts; no hidden sleeps inside the SDK
_transport = RequestsTransport(
    connection_timeout=float(os.getenv("AZURE_CONN_TIMEOUT", "5")),
    read_timeout=float(os.getenv("AZURE_READ_TIMEOUT", "12")),
)

# No SDK retries and ignore Retry-After so we return quickly on 429
_retry = RetryPolicy(
    total=0,
    connect=0,
    read=0,
    status=0,
    respect_retry_after_header=False,
)

_client = ChatCompletionsClient(
    endpoint=AZURE_ENDPOINT,
    credential=AzureKeyCredential(AZURE_API_KEY),
    api_version=AZURE_API_VER,
    transport=_transport,
    retry_policy=_retry,
)

def get_client() -> ChatCompletionsClient:
    return _client

def get_model() -> str:
    return AZURE_MODEL
