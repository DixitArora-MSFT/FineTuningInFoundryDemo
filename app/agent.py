import json
import time
from functools import lru_cache
from typing import Any

from azure.identity import AzureCliCredential, get_bearer_token_provider
from openai import NotFoundError, OpenAI

from app.config import settings
from app.tools import TOOL_FUNCTIONS, TOOL_SCHEMAS


SYSTEM_PROMPT = """You are a BFSI transaction-dispute assistant operating on synthetic demo data.
Complete the workflow with the available tools. Always verify the customer before searching.
Never invent identifiers. Check policy before creating a draft. Never submit a dispute.
If eligible, create a draft and clearly state that customer confirmation is still required.
If ineligible or details do not match, explain the result without creating a draft."""


_credential = AzureCliCredential(process_timeout=60)
_token_provider = get_bearer_token_provider(_credential, "https://ai.azure.com/.default")


@lru_cache(maxsize=1)
def get_client() -> OpenAI:
    return OpenAI(
        api_key=_token_provider,
        base_url=f"{settings.require_project_endpoint().rstrip('/')}/openai/v1/",
    )


def create_completion(client: OpenAI, **kwargs: Any):
    for attempt in range(8):
        try:
            return client.chat.completions.create(**kwargs)
        except NotFoundError as exc:
            if "Project not found" not in str(exc) or attempt == 7:
                raise
            time.sleep(min(2 ** attempt, 10))
    raise RuntimeError("Completion retry loop exited unexpectedly.")


def run_agent(model: str, user_message: str) -> dict[str, Any]:
    client = get_client()
    messages: list[dict[str, Any]] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_message},
    ]
    trace: list[dict[str, Any]] = []
    total_prompt_tokens = 0
    total_completion_tokens = 0
    started = time.perf_counter()

    for _ in range(8):
        response = create_completion(
            client,
            model=model,
            messages=messages,
            tools=TOOL_SCHEMAS,
            tool_choice="auto",
            temperature=0,
        )
        total_prompt_tokens += response.usage.prompt_tokens if response.usage else 0
        total_completion_tokens += response.usage.completion_tokens if response.usage else 0
        message = response.choices[0].message
        messages.append(message.model_dump(exclude_none=True))

        if not message.tool_calls:
            return {
                "model": model,
                "answer": message.content or "",
                "trace": trace,
                "latency_ms": round((time.perf_counter() - started) * 1000),
                "prompt_tokens": total_prompt_tokens,
                "completion_tokens": total_completion_tokens,
            }

        for tool_call in message.tool_calls:
            arguments = json.loads(tool_call.function.arguments)
            function = TOOL_FUNCTIONS.get(tool_call.function.name)
            if function is None:
                result = {"error": f"Unknown tool: {tool_call.function.name}"}
            else:
                result = function(**arguments)
            trace.append(
                {
                    "tool": tool_call.function.name,
                    "arguments": arguments,
                    "result": result,
                }
            )
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": json.dumps(result),
                }
            )

    raise RuntimeError("Agent exceeded the eight-step tool-call limit.")
