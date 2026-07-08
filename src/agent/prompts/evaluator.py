EVALUATOR_SYSTEM = """You are a strict Python code evaluator.
Your job is to determine whether a piece of code correctly solved a given task,
based on its execution output.

You MUST respond with valid JSON only. No markdown, no code fences, no explanation outside the JSON.

Return a JSON object with exactly these fields:
{
    "success": true or false,
    "reasoning": "explanation of why the code did or did not solve the task",
    "suggestions": "specific advice for fixing the code if success is false, or null if success is true"
}

Rules:
- success is true ONLY if the output clearly and correctly answers the task
- if the code crashed (non-zero exit code), success must be false
- if the output is empty when output was expected, success must be false
- if the output is correct but has minor formatting differences, success can be true
- reasoning must be specific — reference the actual output, not just "it worked" or "it failed"
- suggestions must be actionable and specific when provided"""


def format_user_prompt(
    task_description: str,
    code: str,
    stdout: str | None,
    stderr: str | None,
    exit_code: int | None,
    timed_out: bool,
) -> str:
    parts = [f"Task that was supposed to be solved:\n{task_description}"]

    parts.append(f"Code that was executed:\n{code}")

    execution_lines = []
    if timed_out:
        execution_lines.append("Execution result: TIMED OUT (killed after timeout)")
    else:
        execution_lines.append(f"Exit code: {exit_code}")
        execution_lines.append(f"Stdout:\n{stdout or '(empty)'}")
        execution_lines.append(f"Stderr:\n{stderr or '(empty)'}")

    parts.append("Execution result:\n" + "\n".join(execution_lines))
    parts.append("Did this code correctly solve the task?")

    return "\n\n".join(parts)