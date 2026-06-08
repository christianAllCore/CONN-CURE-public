from v30_research.executors.runner import run_task


def test_t06_executor_runs():
    result = run_task("T06")
    assert result["task_id"] == "V30-T06"
    assert "markdown" in result
