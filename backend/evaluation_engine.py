"""E³ evaluation engine: LLM-generated tests + hybrid expected-output verification.

The candidate program is Python because the current E³ backend's DC-GRPO
inference path produces Python. This module deliberately keeps the public API
contract in main.py unchanged.
"""

from __future__ import annotations

import ast
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / ".env")

TEST_CASE_COUNT = 15
TEST_TIMEOUT_SECONDS = 2.0
REFERENCE_TIMEOUT_SECONDS = 2.0
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
OPENROUTER_MODEL = "openrouter/free"
REFERENCE_SOLUTIONS_DIR = Path(__file__).resolve().parent / "reference_solutions"


def _client():
    from openai import OpenAI

    api_key = os.getenv("OPENROUTER_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError(
            "OPENROUTER_API_KEY is missing from backend/.env or the environment."
        )

    return OpenAI(
        base_url=OPENROUTER_BASE_URL,
        api_key=api_key,
        timeout=20.0,
        max_retries=0,
    )


def _strip_fences(text: str) -> str:
    text = (text or "").strip()
    match = re.match(r"^```(?:json)?\s*\n?(.*?)\n?```$", text, flags=re.DOTALL | re.IGNORECASE)
    return match.group(1).strip() if match else text


def _parse_json_array(text: str) -> list[dict[str, Any]]:
    """Extract a JSON array even if the model adds fences or surrounding text."""
    cleaned = (text or "").strip()

    if not cleaned:
        raise ValueError("The test-case model returned an empty response.")

    # First, try parsing the entire response.
    try:
        value = json.loads(cleaned)
        if isinstance(value, list):
            return value
    except json.JSONDecodeError:
        pass

    # Then, search for a JSON array embedded in the response.
    decoder = json.JSONDecoder()

    for index, char in enumerate(cleaned):
        if char != "[":
            continue

        try:
            value, _ = decoder.raw_decode(cleaned[index:])
            if isinstance(value, list):
                return value
        except json.JSONDecodeError:
            continue

    # Include a short preview to make future failures easier to diagnose.
    preview = cleaned[:300].replace("\n", "\\n")
    raise ValueError(
        "The test-case model did not return a valid JSON array. "
        f"Response preview: {preview}"
    )


def _normalise_test_cases(raw_cases: list[dict[str, Any]]) -> list[dict[str, str]]:
    """Validate shape, normalize inputs/outputs, and remove duplicate inputs."""
    cases: list[dict[str, str]] = []
    seen_inputs: set[str] = set()
    for item in raw_cases:
        if not isinstance(item, dict) or "input" not in item or "expected_output" not in item:
            continue
        input_value = item["input"]
        output_value = item["expected_output"]
        if input_value is None or output_value is None:
            continue
        input_text = str(input_value)
        output_text = str(output_value).strip()
        # Empty output can be valid for some problems, but require the key to be
        # explicitly present; do not discard it just because it is empty.
        if len(input_text) > 20_000 or len(output_text) > 20_000:
            continue
        key = input_text.strip()
        if key in seen_inputs:
            continue
        seen_inputs.add(key)
        category = str(item.get("category", "general")).strip().lower()
        if category not in {"normal", "boundary", "edge", "stress", "special", "general"}:
            category = "general"
        cases.append({"input": input_text, "expected_output": output_text, "category": category})
    return cases[:TEST_CASE_COUNT]


def generate_test_cases(problem: str) -> tuple[list[dict[str, str]], str]:
    """Generate 15 unique test cases with bounded retries."""
    client = _client()
    max_attempts = 3
    last_error = "Unknown test-generation error"

    for attempt in range(1, max_attempts + 1):
        print(
            f"[E³ evaluation] Test generation attempt "
            f"{attempt}/{max_attempts}",
            flush=True,
        )

        prompt = f"""Create exactly {TEST_CASE_COUNT} diverse test cases
for the Python programming problem below.

Return ONLY a valid JSON array. Each item must contain:
- input: complete stdin text for one test run
- expected_output: exact stdout from a correct solution
- category: normal, boundary, edge, stress, or special

Requirements:
- Generate exactly {TEST_CASE_COUNT} cases.
- Every input must be unique.
- Include normal, boundary, edge, and stress cases where appropriate.
- Respect the problem constraints.
- Do not invent constraints.
- Do not include Markdown or explanations.
- Ensure all JSON is valid.

Problem:
{problem}
"""

        try:
            response = client.chat.completions.create(
                model=OPENROUTER_MODEL,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You design careful programming test cases. "
                            "Return only a valid JSON array."
                        ),
                    },
                    {"role": "user", "content": prompt},
                ],
                temperature=0.2,
                max_tokens=6000,
            )
            content = response.choices[0].message.content or ""
            raw_cases = _parse_json_array(content)
            cases = _normalise_test_cases(raw_cases)

            if len(cases) != TEST_CASE_COUNT:
                raise ValueError(
                    f"Expected {TEST_CASE_COUNT} unique valid cases; "
                    f"received {len(cases)}."
                )

            actual_model = getattr(response, "model", None) or OPENROUTER_MODEL

            print(
                f"[E³ evaluation] Generated {len(cases)} cases "
                f"using {actual_model}.",
                flush=True,
            )

            return cases, actual_model

        except Exception as exc:
            last_error = f"{type(exc).__name__}: {exc}"
            print(
                f"[E³ evaluation] Attempt {attempt} failed: {last_error}",
                flush=True,
            )

    raise RuntimeError(
        f"Test generation failed after {max_attempts} attempts. "
        f"Last error: {last_error}"
    )

def _problem_key(problem: str) -> str:
    return hashlib.sha256(problem.strip().encode("utf-8")).hexdigest()


def _load_trusted_reference(problem: str) -> str | None:
    """Load an explicitly trusted reference solution, if one has been installed.

    To opt in, place a reviewed Python reference solution at:
    backend/reference_solutions/<sha256-of-trimmed-problem>.py
    The reference program must read stdin and write the expected result to stdout.
    A reference solution is trusted only because a project maintainer placed it
    in this directory; LLM-generated solutions are never treated as trusted.
    """
    path = REFERENCE_SOLUTIONS_DIR / f"{_problem_key(problem)}.py"
    if not path.is_file():
        return None
    return path.read_text(encoding="utf-8")


def _run_python(source: str, stdin_text: str, timeout: float) -> tuple[bool, str, float, str | None]:
    """Execute one Python program in a temporary working directory with timeout.

    This is a basic local runner, NOT a security sandbox. Do not expose this
    endpoint to untrusted public traffic without OS/container isolation.
    """
    start = time.perf_counter()
    with tempfile.TemporaryDirectory(prefix="e3_eval_") as tmp:
        script = Path(tmp) / "solution.py"
        script.write_text(source, encoding="utf-8")
        env = {
            "PATH": os.environ.get("PATH", ""),
            "PYTHONIOENCODING": "utf-8",
            "PYTHONDONTWRITEBYTECODE": "1",
        }
        try:
            completed = subprocess.run(
                [sys.executable, "-I", str(script)],
                input=stdin_text,
                text=True,
                capture_output=True,
                cwd=tmp,
                env=env,
                timeout=timeout,
                check=False,
            )
            elapsed_ms = (time.perf_counter() - start) * 1000.0
            if completed.returncode != 0:
                error = (completed.stderr or f"Process exited with {completed.returncode}").strip()
                return False, completed.stdout or "", elapsed_ms, error[:1200]
            return True, completed.stdout or "", elapsed_ms, None
        except subprocess.TimeoutExpired:
            elapsed_ms = (time.perf_counter() - start) * 1000.0
            return False, "", elapsed_ms, f"Timed out after {timeout:.1f}s"
        except OSError as exc:
            elapsed_ms = (time.perf_counter() - start) * 1000.0
            return False, "", elapsed_ms, str(exc)


def _compile_python(code: str) -> tuple[bool, str | None]:
    try:
        ast.parse(code)
        return True, None
    except SyntaxError as exc:
        return False, f"{exc.msg} (line {exc.lineno})"


def evaluate_python(code: str, problem: str) -> dict[str, Any]:
    """Evaluate generated Python and return the existing E³ score keys plus details."""
    compilation_passed, compile_error = _compile_python(code)
    if not compilation_passed:
        return {
            "compilation": {"passed": False, "error": compile_error},
            "correctness": {"score": 0.0, "passed": 0, "total": 0},
            "efficiency": {"score": 0.0, "runtime_ms": None, "method": "runtime_proxy"},
            "overall": 0.0,
            "evaluation_status": "syntax_error",
        }

    try:
        cases, actual_model = generate_test_cases(problem)
    except Exception as exc:
        # Do not return fabricated scores when test generation is unavailable.
        return {
            "compilation": {"passed": True},
            "correctness": {"score": 0.0, "passed": 0, "total": 0},
            "efficiency": {"score": 0.0, "runtime_ms": None, "method": "runtime_proxy"},
            "overall": 0.0,
            "evaluation_status": "test_generation_failed",
            "evaluation_message": str(exc)[:500],
        }

    reference_code = _load_trusted_reference(problem)
    verification_mode = "trusted_reference" if reference_code else "llm_expected_output_validated_shape_only"

    if reference_code:
        ref_compiles, ref_error = _compile_python(reference_code)
        if not ref_compiles:
            print(f"[E³ evaluation] Ignoring invalid trusted reference: {ref_error}")
            reference_code = None
            verification_mode = "llm_expected_output_validated_shape_only"
        else:
            verified_cases: list[dict[str, str]] = []
            for case in cases:
                ok, output, _, error = _run_python(reference_code, case["input"], REFERENCE_TIMEOUT_SECONDS)
                if not ok:
                    # A trusted reference that fails a generated input means the
                    # input may be invalid; exclude it rather than score against it.
                    print(f"[E³ evaluation] Reference rejected a case: {error or 'execution failed'}")
                    continue
                verified_cases.append({**case, "expected_output": output.strip()})
            cases = verified_cases
            verification_mode = "trusted_reference"

    passed = 0
    runtimes: list[float] = []
    test_results: list[dict[str, Any]] = []
    for index, case in enumerate(cases, start=1):
        ok, output, elapsed_ms, error = _run_python(code, case["input"], TEST_TIMEOUT_SECONDS)
        runtimes.append(elapsed_ms)
        is_correct = ok and output.strip() == case["expected_output"].strip()
        if is_correct:
            passed += 1
        if not is_correct:
            print(f"\n[FAIL] Test case {index}")
            print("Input:", repr(case["input"]))
            print("Expected:", repr(case["expected_output"]))
            print("Actual:", repr(output))
            print("Error:", error)
        test_results.append({
            "index": index,
            "category": case["category"],
            "passed": is_correct,
            "runtime_ms": round(elapsed_ms, 3),
            **({"error": error} if error else {}),
        })

    total = len(cases)
    correctness_score = passed / total if total else 0.0
    average_runtime = sum(runtimes) / len(runtimes) if runtimes else None
    # A bounded runtime proxy for the existing UI. This is NOT the paper's eff@k:
    # that metric requires multiple samples and a benchmark reference runtime.
    efficiency_score = (1.0 / (1.0 + average_runtime / 100.0)) if average_runtime is not None else 0.0
    overall = (1.0 + correctness_score + efficiency_score) / 3.0

    return {
        "compilation": {"passed": True},
        "correctness": {
            "score": round(correctness_score, 4),
            "passed": passed,
            "total": total,
        },
        "efficiency": {
            "score": round(efficiency_score, 4),
            "runtime_ms": round(average_runtime, 3) if average_runtime is not None else None,
            "method": "runtime_proxy_not_paper_eff_at_k",
        },
        "overall": round(overall, 4),
        "evaluation_status": "completed" if total else "no_usable_test_cases",
        "test_case_count": total,
        "test_case_model": actual_model,
        "expected_output_verification": verification_mode,
        "test_results": test_results,
    }
