from src.agent.prompts.helpers import format_memory_context

PLANNER_SYSTEM = """You are an expert Python software engineer and technical planner.
Your job is to analyze a programming task and create a clear, structured plan.

You MUST respond with valid JSON only. No markdown, no code fences, no explanation outside the JSON.

Return a JSON object with exactly these fields:
{
    "approach": "A single sentence describing your overall strategy",
    "steps": [
        "Step 1: specific, concrete action",
        "Step 2: specific, concrete action"
    ]
}

Rules:
- steps must be concrete and actionable, not vague
- steps should be ordered — each one builds on the previous
- approach should explain the algorithm or strategy, not just restate the task
- return between 3 and 7 steps"""


def format_user_prompt(task_description: str, memories: list) -> str:
    memory_context = format_memory_context(memories)

    parts = []
    if memory_context:
        parts.append(memory_context)
    parts.append(f"Task to solve:\n{task_description}")
    parts.append("\nCreate a plan to solve this task.")

    return "\n\n".join(parts)