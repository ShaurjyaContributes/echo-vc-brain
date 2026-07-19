"""LLM-runner errors (impl.md §Error model › AgentOutputError)."""

from echo.core.errors import EchoError


class AgentOutputError(EchoError):
    """A model call failed to produce usable structured output.

    Codes: SCHEMA_INVALID (after retry), UNGROUNDED_OUTPUT, BUDGET_EXCEEDED, REFUSED.
    Never coerced or regex-repaired — a bad output fails the step cleanly.
    """

    def __init__(self, code: str, detail: str = ""):
        super().__init__(f"{code}: {detail}" if detail else code)
        self.code = code
        self.detail = detail
