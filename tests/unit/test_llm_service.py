import pytest
from unittest.mock import AsyncMock, patch
from openai import RateLimitError
from pydantic import ValidationError

from src.services.llm_service import LLMService, LLMParseError
from src.models.plan import Plan
from src.models.code import Code
from src.models.evaluation import Evaluation


# ── Helpers ────────────────────────────────────────────────────────────────────

def make_service_with_mock_llm(text: str, tokens: int = 10) -> LLMService:
    """Create an LLMService whose _call_llm is replaced with a controlled mock."""
    service = LLMService(client=None)

    async def mock_call_llm(system_prompt: str, user_prompt: str) -> tuple[str, int]:
        return (text, tokens)

    service._call_llm = mock_call_llm
    return service


# ── Parsing / Validation Tests (testing LLMService's own logic) ────────────────

async def test_generate_plan_malformed_json_raises():
    service = make_service_with_mock_llm("not valid json {{{")
    with pytest.raises(LLMParseError) as exc_info:
        await service.generate_plan("task", memories=[])
    assert "invalid JSON" in str(exc_info.value)


async def test_generate_plan_schema_mismatch_raises():
    # Valid JSON, but wrong field names — missing 'steps', has 'levels' instead
    service = make_service_with_mock_llm('{"approach": "iterate", "levels": []}')
    with pytest.raises(LLMParseError) as exc_info:
        await service.generate_plan("task", memories=[])
    assert "missing required fields" in str(exc_info.value)


async def test_generate_code_malformed_json_raises():
    service = make_service_with_mock_llm("```json\n{'source': 'print(1)'}\n```")
    with pytest.raises(LLMParseError):
        from src.models.plan import Plan
        plan = Plan(approach="test", steps=["step 1"])
        await service.generate_code("task", plan=plan, error_history=[], memories=[])


async def test_generate_evaluation_schema_mismatch_raises():
    # Valid JSON, but 'success' field is missing
    service = make_service_with_mock_llm('{"reasoning": "looks good"}')
    with pytest.raises(LLMParseError):
        await service.generate_evaluation(
            task_description="task",
            code="print(1)",
            stdout="1",
            stderr=None,
            exit_code=0,
            timed_out=False,
        )


async def test_generate_plan_valid_response_returns_plan():
    service = make_service_with_mock_llm(
        '{"approach": "use iteration", "steps": ["define base case", "iterate"]}'
    )
    plan = await service.generate_plan("task", memories=[])
    assert isinstance(plan, Plan)
    assert plan.approach == "use iteration"
    assert len(plan.steps) == 2


async def test_generate_evaluation_success_path():
    service = make_service_with_mock_llm(
        '{"success": true, "reasoning": "output was correct", "suggestions": null}'
    )
    evaluation = await service.generate_evaluation(
        task_description="task",
        code="print(55)",
        stdout="55",
        stderr=None,
        exit_code=0,
        timed_out=False,
    )
    assert evaluation.success is True
    assert "correct" in evaluation.reasoning


async def test_generate_evaluation_failure_path():
    service = make_service_with_mock_llm(
        '{"success": false, "reasoning": "wrong output", "suggestions": "fix the algorithm"}'
    )
    evaluation = await service.generate_evaluation(
        task_description="task",
        code="print(0)",
        stdout="0",
        stderr=None,
        exit_code=0,
        timed_out=False,
    )
    assert evaluation.success is False
    assert evaluation.suggestions == "fix the algorithm"


async def test_rate_limit_error_propagates_after_retries_exhausted():
    client = AsyncMock()
    client.chat.completions.create.side_effect = RateLimitError(
        "rate limited", response=AsyncMock(), body={}
    )
    service = LLMService(client=client)

    # Patch tenacity's sleep so this test doesn't actually wait 4-8 seconds
    with patch("tenacity.nap.time.sleep"):
        with pytest.raises(RateLimitError):
            await service.generate_plan("task", memories=[])