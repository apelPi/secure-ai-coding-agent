from src.models.code import Code
from src.models.evaluation import Evaluation
from src.models.plan import Plan


class LLMServiceMock:
    """
    Fake LLMService for use in agent orchestrator tests (U25-U27).
    Never calls any real API.

    Args:
        should_succeed: baseline evaluation result once fail_evals_until_attempt
            attempts have passed.
        fail_on: "plan" | "code" | "evaluation" | None — raises RuntimeError from
            that specific method every time it's called.
        fail_evals_until_attempt: evaluations up to and including this attempt
            number return success=False, regardless of should_succeed. Lets you
            simulate "fails once, then succeeds on retry."
    """

    def __init__(
        self,
        should_succeed: bool = True,
        fail_on: str | None = None,
        fail_evals_until_attempt: int = 0,
    ):
        self.should_succeed = should_succeed
        self.fail_on = fail_on
        self.fail_evals_until_attempt = fail_evals_until_attempt
        self.plan_call_count = 0
        self.code_call_count = 0
        self.eval_call_count = 0

    async def generate_plan(self, task_description: str, memories: list) -> Plan:
        self.plan_call_count += 1
        if self.fail_on == "plan":
            raise RuntimeError("mock LLM failure during planning")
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
        if self.fail_on == "code":
            raise RuntimeError("mock LLM failure during coding")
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
        if self.fail_on == "evaluation":
            raise RuntimeError("mock LLM failure during evaluation")

        if self.eval_call_count <= self.fail_evals_until_attempt:
            success = False
        else:
            success = self.should_succeed

        return Evaluation(
            success=success,
            reasoning="mock evaluation — success is configured by the test",
            suggestions=None if success else "fix the implementation",
        )