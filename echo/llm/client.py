"""The only place the Anthropic SDK is called (guardrail #6: no ad-hoc client calls).

`LLMClient` is the seam: the runner depends on the protocol, tests inject `FakeClient`,
runtime injects `AnthropicClient`. Structured output is forced via tool_choice.
"""

from typing import Any, Protocol

from echo.llm.errors import AgentOutputError


class LLMClient(Protocol):
    def call_tool(
        self,
        *,
        model: str,
        system: str,
        user: str,
        tool_name: str,
        tool_schema: dict[str, Any],
        max_tokens: int,
        temperature: float,
    ) -> dict[str, Any]:
        """Return the tool's input dict (the structured result)."""
        ...


class FakeClient:
    """Deterministic test double. Feed it the dicts (or exceptions) to return in order."""

    def __init__(self, responses: list[Any]):
        self._responses = list(responses)
        self.calls: list[dict[str, Any]] = []

    def call_tool(self, **kwargs: Any) -> dict[str, Any]:
        self.calls.append(kwargs)
        if not self._responses:
            raise AssertionError("FakeClient ran out of scripted responses")
        result = self._responses.pop(0)
        if isinstance(result, Exception):
            raise result
        return result


class AnthropicClient:
    """Real client. Reads ANTHROPIC_API_KEY from the environment. Forces the tool call."""

    def __init__(self, api_key: str | None = None):
        import anthropic  # guarded: tests never need the SDK installed

        self._client = anthropic.Anthropic(api_key=api_key) if api_key else anthropic.Anthropic()

    def call_tool(
        self,
        *,
        model: str,
        system: str,
        user: str,
        tool_name: str,
        tool_schema: dict[str, Any],
        max_tokens: int,
        temperature: float,
    ) -> dict[str, Any]:
        message = self._client.messages.create(
            model=model,
            max_tokens=max_tokens,
            temperature=temperature,
            system=system,
            tools=[
                {
                    "name": tool_name,
                    "description": "Return the structured result for this task.",
                    "input_schema": tool_schema,
                }
            ],
            tool_choice={"type": "tool", "name": tool_name},
            messages=[{"role": "user", "content": user}],
        )
        for block in message.content:
            if block.type == "tool_use" and block.name == tool_name:
                return block.input
        raise AgentOutputError("REFUSED", "model did not call the required tool")
