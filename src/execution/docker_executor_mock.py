from src.models.execution import ExecutionResult


class DockerExecutorMock:
    """
    Fake DockerExecutor for agent orchestrator tests (U27).
    Never touches the Docker socket.
    """

    def __init__(
        self,
        exit_code: int = 0,
        stdout: str | None = "ok",
        stderr: str | None = "",
        timed_out: bool = False,
        duration_ms: int = 10,
    ):
        self.exit_code = exit_code
        self.stdout = stdout
        self.stderr = stderr
        self.timed_out = timed_out
        self.duration_ms = duration_ms
        self.call_count = 0

    async def run_code(self, code: str, timeout_s: int = 10) -> ExecutionResult:
        self.call_count += 1
        return ExecutionResult(
            stdout=self.stdout,
            stderr=self.stderr,
            exit_code=self.exit_code,
            duration_ms=self.duration_ms,
            timed_out=self.timed_out,
            container_id=None,
        )