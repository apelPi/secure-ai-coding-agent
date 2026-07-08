from src.agent.prompts.helpers import format_memory_context, format_error_history
from src.models.plan import Plan

CODER_SYSTEM = """You are an expert Python programmer.
Your job is to write correct, clean Python code that solves a given task.

You MUST respond with valid JSON only. No markdown, no code fences, no explanation outside the JSON.

Return a JSON object with exactly these fields:
{
    "source": "your complete Python code as a single string, using \\n for newlines",
    "language": "python"
}

Rules:
- source must be complete, runnable Python code
- do not import external libraries — only Python standard library is available
- code must print the final answer to stdout using print()
- do not use input() — all values must be hardcoded or computed
- if prior attempts failed, you MUST fix the specific issues mentioned in the feedback
- never repeat the exact same code that already failed"""


def format_user_prompt(
    task_description: str,
    plan: Plan,
    error_history: list,
    memories: list,
) -> str:
    parts = []

    memory_context = format_memory_context(memories)
    if memory_context:
        parts.append(memory_context)

    parts.append(f"Task:\n{task_description}")

    parts.append(
        f"Plan to follow:\nApproach: {plan.approach}\n"
        + "\n".join(f"{i+1}. {step}" for i, step in enumerate(plan.steps))
    )

    error_context = format_error_history(error_history)
    if error_context:
        parts.append(error_context)

    parts.append("Write Python code that solves this task.")

    return "\n\n".join(parts)