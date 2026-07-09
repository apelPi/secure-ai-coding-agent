from enum import Enum


class TaskStatus(str, Enum):
    PENDING = "PENDING"
    PLANNING = "PLANNING"
    CODING = "CODING"
    EXECUTING = "EXECUTING"
    EVALUATING = "EVALUATING"
    DEBUGGING = "DEBUGGING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


VALID_TRANSITIONS: dict[TaskStatus, set[TaskStatus]] = {
    TaskStatus.PENDING: {TaskStatus.PLANNING, TaskStatus.FAILED},
    TaskStatus.PLANNING: {TaskStatus.CODING, TaskStatus.FAILED},
    TaskStatus.CODING: {TaskStatus.EXECUTING, TaskStatus.FAILED},
    TaskStatus.EXECUTING: {TaskStatus.EVALUATING, TaskStatus.FAILED},
    TaskStatus.EVALUATING: {TaskStatus.DEBUGGING, TaskStatus.COMPLETED, TaskStatus.FAILED},
    TaskStatus.DEBUGGING: {TaskStatus.CODING, TaskStatus.FAILED},
    TaskStatus.COMPLETED: set(),  # terminal — no transitions out
    TaskStatus.FAILED: set(),     # terminal — no transitions out
}


def can_transition(from_status: TaskStatus, to_status: TaskStatus) -> bool:
    return to_status in VALID_TRANSITIONS.get(from_status, set())