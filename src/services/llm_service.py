import json

import structlog
from openai import AsyncOpenAI
from pydantic import ValidationError

from src.agent.prompts.coder import CODER_SYSTEM
from src.agent.prompts.coder import format_user_prompt as format_coder_prompt
from src.agent.prompts.planner import PLANNER_SYSTEM
from src.agent.prompts.planner import format_user_prompt as format_planner_prompt
from src.models.code import Code
from src.models.plan import Plan

from src.config import settings

logger = structlog.get_logger()


class LLMParseError(Exception):
    """Raised when the LLM response cannot be parsed into the expected Pydantic model."""


class LLMService:

    def __init__(self, client: AsyncOpenAI):
        self.client = client

    async def generate_plan(self, task_description: str, memories: list) -> Plan:
        user_prompt = format_planner_prompt(task_description, memories)

        response = await self.client.chat.completions.create(
            model=settings.llm_model,
            messages=[
                {"role": "system", "content": PLANNER_SYSTEM},
                {"role": "user", "content": user_prompt},
            ],
            response_format={"type": "json_object"},
            max_tokens=2048,
            temperature=0.1,
        )

        text = response.choices[0].message.content
        tokens_used = response.usage.total_tokens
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

        response = await self.client.chat.completions.create(
            model=settings.llm_model,
            messages=[
                {"role": "system", "content": CODER_SYSTEM},
                {"role": "user", "content": user_prompt},
            ],
            response_format={"type": "json_object"},
            max_tokens=2048,
            temperature=0.1,
        )

        text = response.choices[0].message.content
        tokens_used = response.usage.total_tokens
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