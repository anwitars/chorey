import pytest

from chorey import Step
from chorey.error import PipelineError, UnreachableCodeReachedError
from chorey.step import FailureConfig


def test_immutability():
    async def a(_: int) -> int: ...

    original_config = FailureConfig(max_attempts=2, delay_seconds=1.0)
    step = Step(func=a, name="a", failure_config=original_config)

    copied_config = original_config.copy_with(max_attempts=5)
    copied = step.copy_with(failure_config=copied_config)

    assert copied is not step
    assert copied.failure_config is not step.failure_config

    assert step.failure_config is not None
    assert step.failure_config.max_attempts == 2
    assert step.failure_config.delay_seconds == 1.0

    assert copied.failure_config is not None
    assert copied.failure_config.max_attempts == 5


@pytest.mark.asyncio
async def test_run_single():
    async def a(input: int) -> int:
        return input + 1

    step = Step(func=a, name="a")

    assert await step(5) == 6


@pytest.mark.asyncio
async def test_run_chain():
    async def a(input: int) -> int:
        return input + 1

    async def b(input: int) -> int:
        return input * 2

    step = Step[int, int, int](func=a, name="a")
    next_step = Step(func=b, name="b", previous=step)

    assert await next_step.feed(5) == 12  # (5 + 1) * 2


@pytest.mark.asyncio
async def test_retry_after_one_failed():
    failed_count = 0

    async def a(input: int) -> int:
        nonlocal failed_count

        if failed_count == 0:
            failed_count += 1
            raise ValueError()

        return input + 1

    async def b(input: int) -> int:
        return input * 2

    step = Step[int, int, int](func=a, name="a").retry(max_attempts=2, delay_seconds=0)
    next_step = Step(func=b, name="b", previous=step)

    assert await next_step.feed(5) == 12  # (5 + 1) * 2
    assert failed_count == 1


@pytest.mark.asyncio
async def test_retry_delay():
    from time import perf_counter

    start = perf_counter()
    max_attempts = 5
    delay_seconds = 0.5
    expected_delay = delay_seconds * (max_attempts - 1)
    tolerance = 0.1  # Allow some tolerance for timing variations

    async def a(_: int) -> int:
        raise ValueError()

    step = Step[int, int, int](
        func=a,
        name="a",
        failure_config=FailureConfig(
            max_attempts=max_attempts,
            delay_seconds=delay_seconds,
        ),
    )

    with pytest.raises(PipelineError):
        await step(5)

    duration = perf_counter() - start
    assert duration >= expected_delay - tolerance
    assert duration <= expected_delay + tolerance + 0.5  # Extra buffer for execution time


@pytest.mark.asyncio
async def test_retry_after_all():
    error = ValueError()

    async def a(input: int) -> int:
        return input + 1

    async def b(_: int) -> int:
        raise error

    step = Step[int, int, int](func=a, name="a", failure_config=FailureConfig(max_attempts=2))
    next_step = Step(func=b, name="b", previous=step)

    with pytest.raises(PipelineError) as exc_info:
        await next_step.feed(5)

    exc = exc_info.value
    assert exc.step_name == "b"
    assert exc.input == 6
    assert exc.original_exception is error


@pytest.mark.asyncio
@pytest.mark.parametrize("is_async", [True, False])
async def test_on_failure(is_async: bool):
    error = ValueError()
    on_failure_called = False

    async def async_on_failure(input: int, exc: Exception) -> None:
        nonlocal on_failure_called
        on_failure_called = True
        assert input == 6
        assert exc is error

    def sync_on_failure(input: int, exc: Exception) -> None:
        nonlocal on_failure_called
        on_failure_called = True
        assert input == 6
        assert exc is error

    on_failure = async_on_failure if is_async else sync_on_failure

    async def a(input: int) -> int:
        return input + 1

    async def b(_: int) -> int:
        raise error

    step = Step[int, int, int](func=a, name="a")
    next_step = step.next(b, name="b").on_failure_do(on_failure)

    with pytest.raises(PipelineError):
        await next_step.feed(5)

    assert on_failure_called


def test_step_decorator():
    from typing import assert_type

    from chorey import step

    async def a(input: int) -> int:
        return input + 1

    first_step = step(a, name="a")
    assert_type(first_step, Step[int, int, int])


@pytest.mark.asyncio
async def test_unreachable_code():
    async def a(_: int) -> int:
        return 1

    step = Step[int, int, int](func=a, name="a", failure_config=FailureConfig.model_construct(max_attempts=0))

    with pytest.raises(UnreachableCodeReachedError):
        await step(5)
