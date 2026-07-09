import json

import structlog
from openai import AsyncOpenAI, RateLimitError
from pydantic import ValidationError
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from src.agent.prompts.coder import CODER_SYSTEM
from src.agent.prompts.coder import format_user_prompt as format_coder_prompt
from src.agent.prompts.evaluator import EVALUATOR_SYSTEM
from src.agent.prompts.evaluator import format_user_prompt as format_evaluator_prompt
from src.agent.prompts.planner import PLANNER_SYSTEM
from src.agent.prompts.planner import format_user_prompt as format_planner_prompt
from src.config import settings
from src.models.code import Code
from src.models.evaluation import Evaluation
from src.models.plan import Plan

logger = structlog.get_logger()


class LLMParseError(Exception):
    """Raised when the LLM response cannot be parsed into the expected Pydantic model."""


class LLMService:

    def __init__(self, client: AsyncOpenAI):
        self.client = client

    @retry(
        retry=retry_if_exception_type(RateLimitError),
        wait=wait_exponential(multiplier=1, min=4, max=60),
        stop=stop_after_attempt(3),
        reraise = True,
    )
    async def _call_llm(self, system_prompt: str, user_prompt: str) -> tuple[str, int]:
        response = await self.client.chat.completions.create(
            model=settings.llm_model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            response_format={"type": "json_object"},
            max_tokens=2048,
            temperature=0.1,
        )
        return response.choices[0].message.content, response.usage.total_tokens

    async def generate_plan(self, task_description: str, memories: list) -> Plan:
        user_prompt = format_planner_prompt(task_description, memories)
        text, tokens_used = await self._call_llm(PLANNER_SYSTEM, user_prompt)
        logger.info("llm_call", method="generate_plan", tokens=tokens_used)

        try:
            data = json.loads(text)
            return Plan(**data)
        except json.JSONDecodeError as e:
            raise LLMParseError(
                f"generate_plan: invalid JSON from LLM: {e}\nRaw: {text}"
            ) from e
        except ValidationError as e:
            raise LLMParseError(
                f"generate_plan: response missing required fields: {e}\nRaw: {text}"
            ) from e

    async def generate_code(
        self,
        task_description: str,
        plan: Plan,
        error_history: list,
        memories: list,
    ) -> Code:
        user_prompt = format_coder_prompt(task_description, plan, error_history, memories)
        text, tokens_used = await self._call_llm(CODER_SYSTEM, user_prompt)
        logger.info("llm_call", method="generate_code", tokens=tokens_used)

        try:
            data = json.loads(text)
            return Code(**data)
        except json.JSONDecodeError as e:
            raise LLMParseError(
                f"generate_code: invalid JSON from LLM: {e}\nRaw: {text}"
            ) from e
        except ValidationError as e:
            raise LLMParseError(
                f"generate_code: response missing required fields: {e}\nRaw: {text}"
            ) from e

    async def generate_evaluation(
        self,
        task_description: str,
        code: str,
        stdout: str | None,
        stderr: str | None,
        exit_code: int | None,
        timed_out: bool,
    ) -> Evaluation:
        user_prompt = format_evaluator_prompt(
            task_description, code, stdout, stderr, exit_code, timed_out
        )
        text, tokens_used = await self._call_llm(EVALUATOR_SYSTEM, user_prompt)
        logger.info("llm_call", method="generate_evaluation", tokens=tokens_used)

        try:
            data = json.loads(text)
            return Evaluation(**data)
        except json.JSONDecodeError as e:
            raise LLMParseError(
                f"generate_evaluation: invalid JSON from LLM: {e}\nRaw: {text}"
            ) from e
        except ValidationError as e:
            raise LLMParseError(
                f"generate_evaluation: response missing required fields: {e}\nRaw: {text}"
            ) from e