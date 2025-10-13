from typing import Awaitable

from pytest import mark, raises

from pype import step
from pype.error import PypelineError


async def _multiply_by_two(input: int) -> int:
    return input * 2


@mark.asyncio
async def test_feed():
    @step
    async def first(input: str) -> int:
        return len(input)

    @first.next
    def second(input: int) -> Awaitable[int]:
        return _multiply_by_two(input)

    @second.next
    async def third(input: int) -> bool:
        return input > 5

    assert await first.feed("hello") == 5
    assert await second.feed("hello") == 10
    assert await third.feed("hello") is True


@mark.asyncio
async def test_branching():
    async def a(input: int) -> float:
        return input / 2

    async def b_a_a(input: float) -> int:
        return int(input * 3)

    async def b_a_b(input: int) -> str:
        return str(input)

    async def b_b(input: float) -> str:
        return f"Value: {input}"

    async def c(input: tuple[str, str]) -> str:
        return " & ".join(input)

    pipeline = (
        step(a)
        .branch(
            step(b_a_a).next(b_a_b),
            step(b_b),
        )
        .merge(c)
    )

    result = await pipeline.feed(10)
    assert result == "15 & Value: 5.0"


@mark.asyncio
async def test_routing():
    async def start(input: str) -> str:
        return input

    async def a(input: str) -> int:
        return len(input)

    async def b(input: str) -> str:
        return input.upper()

    async def c(input: int | str) -> str:
        if isinstance(input, int):
            return f"Length: {input}"

        return f"Uppercase: {input}"

    pipeline = (
        step(start)
        .route(
            step(a),
            step(b),
            selector=lambda x: 0 if len(x) < 5 else 1,
        )
        .next(c)
    )

    assert await pipeline.feed("hi") == "Length: 2"
    assert await pipeline.feed("hello") == "Uppercase: HELLO"


@mark.asyncio
async def test_retry():
    call_count = 0

    async def flaky_step(input: int) -> int:
        nonlocal call_count
        call_count += 1
        if call_count < 3:
            raise ValueError("Simulated failure")
        return input * 2

    pipeline = step(flaky_step).retry(max_attempts=5, delay_seconds=0)

    result = await pipeline.feed(5)
    assert result == 10
    assert call_count == 3


@mark.asyncio
async def test_on_failure():
    async def a(input: int) -> int:
        return input

    async def b(_: int) -> int:
        raise ValueError("b")

    async def c(input: int) -> int:
        return input

    failure_exc: Exception | None = None

    def on_failure(_: int, exc: Exception) -> None:
        nonlocal failure_exc
        failure_exc = exc

    pipeline = step(a).next(b).on_failure_do(on_failure).next(c)

    with raises(PypelineError):
        await pipeline.feed(3)

    assert failure_exc is not None
    assert isinstance(failure_exc, ValueError)
    assert failure_exc.args[0] == "b"


@mark.asyncio
async def test_retry_exhausted():
    call_count = 0

    async def always_failing_step(input: int) -> int:
        nonlocal call_count
        _ = input

        call_count += 1
        raise ValueError("Simulated failure")

    pipeline = step(always_failing_step).retry(max_attempts=3, delay_seconds=0)

    with raises(PypelineError) as exc_info:
        await pipeline.feed(5)

    assert call_count == 3
    assert exc_info.value.step_name == "always_failing_step"
    assert isinstance(exc_info.value.original_exception, ValueError)
    assert exc_info.value.original_exception.args[0] == "Simulated failure"


@mark.asyncio
async def test_exception_handling():
    async def first(input: int) -> int:
        return input

    async def second(input: int) -> int:
        _ = input
        raise ValueError("second")

    async def third(input: int) -> int:
        return input

    pipeline = step(first).next(second).next(third)

    with raises(PypelineError) as exc_info:
        await pipeline.feed(3)

    assert exc_info.value.step_name == "second"
    assert exc_info.value.input == 3

    assert isinstance(exc_info.value.original_exception, ValueError)
    assert exc_info.value.original_exception.args[0] == "second"


@mark.asyncio
async def test_multithreading():
    import asyncio
    import threading
    import time
    from concurrent.futures import ThreadPoolExecutor
    from dataclasses import dataclass, field
    from typing import Final

    @dataclass
    class Counter:
        value: int = 0
        lock: Final[threading.Lock] = field(default_factory=threading.Lock, init=False)

        def increment(self) -> int:
            with self.lock:
                self.value += 1
                return self.value

    @dataclass
    class State:
        counter: Final[Counter] = field(default_factory=Counter, init=False)

    async def first(input: State) -> State:
        time.sleep(0.001)  # Simulate some processing delay
        input.counter.increment()
        return input

    async def second(input: State) -> State:
        time.sleep(0.001)  # Simulate some processing delay
        input.counter.increment()
        return input

    pipeline = step(first).next(second)
    state = State()

    def run_pipeline():
        asyncio.run(pipeline.feed(state))

    with ThreadPoolExecutor(max_workers=10) as executor:
        futures = [executor.submit(run_pipeline) for _ in range(1000)]
        for future in futures:
            future.result()

    assert state.counter.value == 2000


# TODO: this has been temporarily removed
# @mark.asyncio
# async def test_already_has_next():
#     async def first(input: int) -> int:
#         return input
#
#     async def second(input: int) -> int:
#         return input
#
#     async def second_again(input: int) -> int:
#         return input
#
#     first_node = step(first)
#     first_node.next(second)
#
#     with raises(StepAlreadyHasNextError) as exc_info:
#         first_node.next(second_again)
#
#     assert exc_info.value.step_name == "first"
#     assert exc_info.value.current_next_name == "second"
#     assert exc_info.value.next_name == "second_again"
