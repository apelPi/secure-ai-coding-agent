from src.models.execution_error import ExecutionError


def format_memory_context(memories: list) -> str:
    if not memories:
        return ""
    lines = ["Relevant past solutions:"]
    for m in memories:
        lines.append(f"Task: {m.task_description}")
        lines.append(f"Code:\n{m.code[:300]}")
        if m.execution_summary:
            lines.append(f"Result: {m.execution_summary}")
        lines.append("")
    return "\n".join(lines)


def format_error_history(errors: list[ExecutionError]) -> str:
    if not errors:
        return ""
    lines = ["Previous failed attempts — do NOT repeat these mistakes:"]
    for e in errors:
        lines.append(f"\nAttempt {e.attempt_number}:")
        lines.append(f"Code:\n{e.code}")
        if e.stdout:
            lines.append(f"Stdout: {e.stdout[:200]}")
        if e.stderr:
            lines.append(f"Stderr: {e.stderr[:300]}")
        if e.exit_code is not None:
            lines.append(f"Exit code: {e.exit_code}")
        if e.evaluator_feedback:
            lines.append(f"Evaluator feedback: {e.evaluator_feedback}")
    return "\n".join(lines)