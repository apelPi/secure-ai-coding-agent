# src/services/llm_service_mock.py
from src.models.code import Code
from src.models.evaluation import Evaluation
from src.models.plan import Plan


class LLMServiceMock:
    """
    Fake LLMService for use in agent orchestrator tests (U25-U27).
    Never calls any real API.
    """

    def __init__(self, should_succeed: bool = True):
        self.should_succeed = should_succeed
        self.plan_call_count = 0
        self.code_call_count = 0
        self.eval_call_count = 0

    async def generate_plan(self, task_description: str, memories: list) -> Plan:
        self.plan_call_count += 1
        return Plan(
            approach="use iteration to compute the result",
            steps=[
                "define the function signature",
                "implement the logic",
                "print the result",
            ],
        )

    async def generate_code(
        self,
        task_description: str,
        plan: Plan,
        error_history: list,
        memories: list,
    ) -> Code:
        self.code_call_count += 1
        return Code(
            source=(
                "def solve():\n"
                "    result = 55  # hardcoded for mock\n"
                "    print(result)\n"
                "\n"
                "solve()"
            )
        )

    async def generate_evaluation(
        self,
        task_description: str,
        code: str,
        stdout: str | None,
        stderr: str | None,
        exit_code: int | None,
        timed_out: bool,
    ) -> Evaluation:
        self.eval_call_count += 1
        return Evaluation(
            success=self.should_succeed,
            reasoning="mock evaluation — success is hardcoded",
            suggestions=None if self.should_succeed else "fix the implementation",
        )