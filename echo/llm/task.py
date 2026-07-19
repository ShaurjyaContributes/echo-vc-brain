"""LLMTask runner (impl.md §The LLMTask contract).

Structured output is mandatory: the Pydantic OutputModel becomes the tool schema and
the model MUST call it. A response that fails validation is retried once with the error
appended, then fails with AgentOutputError — never coerced, never regex-repaired.
"""

import os
from dataclasses import dataclass

from pydantic import BaseModel, ValidationError

from echo.llm.client import LLMClient
from echo.llm.errors import AgentOutputError

_MODEL_ENV = {"haiku": ("ECHO_MODEL_FAST", "claude-haiku-4-5-20251001"),
              "sonnet": ("ECHO_MODEL_DEEP", "claude-sonnet-4-6")}


def resolve_model(tier: str) -> str:
    env_key, default = _MODEL_ENV[tier]
    return os.environ.get(env_key, default)


def pydantic_tool_schema(model: type[BaseModel]) -> dict:
    return model.model_json_schema()


@dataclass(frozen=True)
class LLMTask:
    """A declared model call. Not a Pydantic model — it holds a type, and it's config."""

    task_id: str  # stable, e.g. "deck.extract_claims"
    model: str  # "haiku" | "sonnet"
    prompt_version: str  # bumped on any prompt edit; stored on every output
    system: str
    output_model: type[BaseModel]  # -> tool schema; the model must return this shape
    max_tokens: int = 1024
    temperature: float = 0.0
    retry_attempts: int = 2  # 2 total tries = one validation-retry, then fail


def run_task(task: LLMTask, client: LLMClient, user_prompt: str) -> BaseModel:
    schema = pydantic_tool_schema(task.output_model)
    tool_name = task.task_id.replace(".", "_")
    prompt = user_prompt
    last_error = ""

    for _ in range(task.retry_attempts):
        raw = client.call_tool(
            model=resolve_model(task.model),
            system=task.system,
            user=prompt,
            tool_name=tool_name,
            tool_schema=schema,
            max_tokens=task.max_tokens,
            temperature=task.temperature,
        )
        try:
            output = task.output_model.model_validate(raw)
            from echo.llm import trace  # local import avoids any import cycle

            trace.record_step(
                task_id=task.task_id, model=task.model, prompt_version=task.prompt_version,
                prompt=user_prompt, conclusion=f"{task.output_model.__name__} produced",
            )
            return output
        except ValidationError as e:
            last_error = str(e)
            prompt = (
                f"{user_prompt}\n\nYour previous tool call failed schema validation:\n"
                f"{last_error}\nReturn a corrected tool call that satisfies the schema."
            )

    raise AgentOutputError("SCHEMA_INVALID", f"after {task.retry_attempts} attempts: {last_error}")
