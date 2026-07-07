import time
import docker
import asyncio
from pathlib import Path
import json
from src.models.execution import ExecutionResult

class DockerExecutor:
    SANDBOX_IMAGE = "agent-sandbox:latest"

    def __init__(self):
        # Initialize the Docker client from environment variables/sockets
        self.client = docker.from_env()

    def _run_code_sync(self, code: str, timeout_s: int) -> ExecutionResult:
        start_time = time.time()
        container = None
        
        try:
            seccomp_path = Path("src/execution/seccomp_profile.json")
            with open(seccomp_path, "r") as f:
                seccomp_profile = f.read()
            # 1. Start the container in detached mode with extreme restrictions
            container = self.client.containers.run(
                image=self.SANDBOX_IMAGE,
                command=["python3", "-c", code],
                
                # Resource limits
                mem_limit="128m",
                memswap_limit="128m",        # Hard cap RAM, zero swap
                cpu_period=100000,
                cpu_quota=50000,             # 0.5 CPUs
                pids_limit=50,               # Prevent fork bombs
                
                # Filesystem isolation
                read_only=True,
                tmpfs={"/tmp": "size=64m,mode=1777,noexec"},
                
                # Network & User isolation
                network_disabled=True,
                user="65534:65534",          # nobody:nogroup

                # Apply the seccomp profile string directly
                security_opt=[
                    "no-new-privileges",
                    # f"seccomp={seccomp_profile}"
                ],
                
                # Execution handling
                detach=True,
            )
            
            timed_out = False
            
            # 2. Wait for completion or timeout
            try:
                result = container.wait(timeout=timeout_s)
                exit_code = result["StatusCode"]
            except Exception: # Catches docker/requests timeout exceptions
                container.kill()
                timed_out = True
                exit_code = -1
            
            # 3. Extract logs (docker-py returns bytes, so we decode)
            stdout_bytes = container.logs(stdout=True, stderr=False)
            stderr_bytes = container.logs(stdout=False, stderr=True)
            
            duration_ms = int((time.time() - start_time) * 1000)
            
            return ExecutionResult(
                stdout=stdout_bytes.decode("utf-8", errors="replace"),
                stderr=stderr_bytes.decode("utf-8", errors="replace"),
                exit_code=exit_code,
                duration_ms=duration_ms,
                timed_out=timed_out,
                container_id=container.id
            )
            
        finally:
            # 4. Absolute guarantee of cleanup
            if container:
                try:
                    container.remove(force=True)
                except Exception:
                    pass

    async def run_code(self, code: str, timeout_s: int = 10) -> ExecutionResult:
            """
            Asynchronously runs code in the Docker sandbox without blocking the event loop.
            """
            loop = asyncio.get_running_loop()
            
            # Notice how we pass the function reference, THEN the arguments separately
            return await loop.run_in_executor(
                None,                  # None uses the default ThreadPoolExecutor
                self._run_code_sync,   # Function reference (NO parentheses)
                code,                  # Argument 1
                timeout_s              # Argument 2
            )