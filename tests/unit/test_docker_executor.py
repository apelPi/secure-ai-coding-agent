import pytest
import pytest_asyncio
from src.execution.docker_executor import DockerExecutor

# Note: ExecutionResult moved to src/models/execution.py based on your excellent suggestion

@pytest_asyncio.fixture
async def executor():
    """Provides a clean executor instance for each test."""
    return DockerExecutor()


async def test_happy_path(executor: DockerExecutor):
    result = await executor.run_code("print(2 + 2)")
    
    assert result.exit_code == 0
    assert result.stdout.strip() == "4"
    assert result.timed_out is False


async def test_timeout(executor: DockerExecutor):
    # This infinite loop will be killed by our 2-second timeout limit
    result = await executor.run_code("while True: pass", timeout_s=2)
    
    assert result.timed_out is True
    assert result.exit_code == -1


async def test_network_isolation(executor: DockerExecutor):
    # Attempt to ping Google. Because of --network none, this must fail.
    code = "import urllib.request; urllib.request.urlopen('http://google.com')"
    result = await executor.run_code(code)
    
    # The container ran successfully, but the script inside failed
    assert result.exit_code != 0
    assert result.timed_out is False
    assert "urllib.error.URLError" in result.stderr or "Name or service not known" in result.stderr


async def test_memory_limit(executor: DockerExecutor):
    # Attempt to allocate ~500MB of RAM. Our cgroup limit is 128MB.
    # The Linux OOM killer should instantly terminate this with exit code 137.
    code = "x = bytearray(1024 * 1024 * 500)"
    result = await executor.run_code(code)
    
    assert result.exit_code == 137  # 137 is standard Linux code for OOM Kill