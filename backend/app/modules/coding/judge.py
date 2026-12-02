"""Deterministic test-case judging comparators and execution orchestrator."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Any

from app.adapters.execution.gateway import (
    CodeExecutionGateway,
    ExecutionLanguage,
    ExecutionRequest,
    ExecutionResult,
)
from app.modules.coding.models import CodingProblem, ProblemTestCase


def _norm_ws(text: str) -> str:
    return "\n".join(" ".join(line.split()) for line in text.strip().splitlines())


def compare_outputs(
    *,
    actual: str,
    expected: str,
    mode: str = "normalized_whitespace",
    float_tolerance: float = 1e-6,
) -> bool:
    """Compare execution stdout against expected output using configured rubric."""
    if mode == "exact":
        return actual == expected
    if mode == "unordered_tokens":
        a_lines = sorted(_norm_ws(actual).splitlines())
        e_lines = sorted(_norm_ws(expected).splitlines())
        return a_lines == e_lines
    if mode == "float_tolerance":
        a_toks = actual.split()
        e_toks = expected.split()
        if len(a_toks) != len(e_toks):
            return False
        try:
            return all(
                abs(float(x) - float(y)) <= float_tolerance
                for x, y in zip(a_toks, e_toks, strict=True)
            )
        except ValueError:
            return False
    return _norm_ws(actual) == _norm_ws(expected)


@dataclass(frozen=True)
class JudgedExecutionOutput:
    """Complete verdict plus sanitized public-only details & hidden aggregates."""

    status: str
    public_results: list[dict[str, Any]]
    hidden_passed_count: int
    hidden_total_count: int
    runtime_ms: float | None
    memory_kb: int | None
    stdout_excerpt: str
    stderr_excerpt: str
    compile_error: str
    job_traces: list[dict[str, Any]]


def _preview(text: str, limit: int = 300) -> str:
    return text[:limit] + ("..." if len(text) > limit else "")


def _non_passing_status(res: ExecutionResult) -> str:
    if res.status in {
        "compilation_error",
        "runtime_error",
        "time_limit_exceeded",
        "memory_limit_exceeded",
        "output_limit_exceeded",
        "internal_execution_error",
        "cancelled",
    }:
        return res.status
    return "wrong_answer"


async def evaluate_problem_execution(
    *,
    gateway: CodeExecutionGateway,
    user_id: uuid.UUID,
    problem: CodingProblem,
    language: ExecutionLanguage,
    source_code: str,
    include_hidden: bool,
    custom_stdin: str | None = None,
) -> JudgedExecutionOutput:
    """Execute custom stdin OR test-suite evaluation across CodeExecutionGateway.

    SECURITY: Hidden test inputs and expected outputs are NEVER copied into public_results,
    stdout/stderr excerpts, or error payloads.
    """
    if custom_stdin is not None:
        res = await gateway.execute(
            ExecutionRequest(
                user_id=user_id,
                language=language,
                source_code=source_code,
                stdin=custom_stdin,
            )
        )
        return JudgedExecutionOutput(
            status=res.status,
            public_results=[
                {
                    "case_number": 1,
                    "kind": "custom_input",
                    "passed": res.status == "accepted",
                    "input": _preview(custom_stdin),
                    "actual_output": _preview(res.stdout, 1000),
                    "stderr": _preview(res.stderr, 500),
                    "runtime_ms": res.runtime_ms,
                    "memory_kb": res.memory_kb,
                }
            ],
            hidden_passed_count=0,
            hidden_total_count=0,
            runtime_ms=res.runtime_ms,
            memory_kb=res.memory_kb,
            stdout_excerpt=_preview(res.stdout, 1000),
            stderr_excerpt=_preview(res.stderr, 500),
            compile_error=_preview(res.compile_output, 1000),
            job_traces=[
                {
                    "provider": res.worker_provider,
                    "token": res.external_token,
                    "status": res.status,
                    "exit_code": res.exit_code,
                    "wall_time_ms": res.runtime_ms,
                    "memory_kb": res.memory_kb,
                }
            ],
        )

    cases: list[ProblemTestCase] = list(problem.test_cases)
    public_cases = [c for c in cases if not c.is_hidden]
    hidden_cases = [c for c in cases if c.is_hidden] if include_hidden else []
    run_list = public_cases + hidden_cases

    public_results: list[dict[str, Any]] = []
    hidden_passed = 0
    overall_status = "accepted"
    max_rt: float | None = None
    max_mem: int | None = None
    first_stdout = ""
    first_stderr = ""
    first_compile = ""
    traces: list[dict[str, Any]] = []

    for idx, tc in enumerate(run_list, start=1):
        res = await gateway.execute(
            ExecutionRequest(
                user_id=user_id,
                language=language,
                source_code=source_code,
                stdin=tc.input_data,
            )
        )
        traces.append(
            {
                "provider": res.worker_provider,
                "token": res.external_token,
                "status": res.status,
                "exit_code": res.exit_code,
                "wall_time_ms": res.runtime_ms,
                "memory_kb": res.memory_kb,
            }
        )
        if res.runtime_ms is not None:
            max_rt = max(max_rt or 0.0, res.runtime_ms)
        if res.memory_kb is not None:
            max_mem = max(max_mem or 0, res.memory_kb)

        if res.compile_output and not first_compile:
            first_compile = _preview(res.compile_output, 1000)

        passed = res.status == "accepted" and compare_outputs(
            actual=res.stdout,
            expected=tc.expected_output,
            mode=problem.output_compare_mode,
            float_tolerance=problem.float_tolerance,
        )

        if not tc.is_hidden:
            if not first_stdout and res.stdout:
                first_stdout = _preview(res.stdout, 1000)
            if not first_stderr and res.stderr:
                first_stderr = _preview(res.stderr, 500)
            public_results.append(
                {
                    "case_number": idx,
                    "kind": "public_test",
                    "passed": passed,
                    "status": "accepted" if passed else _non_passing_status(res),
                    "input": _preview(tc.input_data),
                    "expected_output": _preview(tc.expected_output),
                    "actual_output": _preview(res.stdout),
                    "stderr": _preview(res.stderr, 300),
                    "runtime_ms": res.runtime_ms,
                }
            )
        else:
            if passed:
                hidden_passed += 1

        if not passed and overall_status == "accepted":
            overall_status = _non_passing_status(res)
            # Halt immediately on compilation/infrastructure errors to save worker cycles
            if overall_status in {"compilation_error", "internal_execution_error", "cancelled"}:
                break

    return JudgedExecutionOutput(
        status=overall_status,
        public_results=public_results,
        hidden_passed_count=hidden_passed,
        hidden_total_count=len(hidden_cases),
        runtime_ms=max_rt,
        memory_kb=max_mem,
        stdout_excerpt=first_stdout,
        stderr_excerpt=first_stderr,
        compile_error=first_compile,
        job_traces=traces,
    )
