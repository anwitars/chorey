from typing import Awaitable

from pytest import mark, raises

from pype.node import Node, NodeAlreadyHasNextError, node


async def _multiply_by_two(input: int) -> int:
    return input * 2


@mark.asyncio
async def test_basic():
    step = Node(_multiply_by_two, name="Multiply by Two")
    assert await step(3) == 6


@mark.asyncio
async def test_decorator():
    step = node(_multiply_by_two)
    assert await step(4) == 8

    @node
    async def step(input: int) -> int:
        return input + 3

    assert await step(4) == 7


@mark.asyncio
async def test_feed():
    @node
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
async def test_feed_pure_functions():
    async def first(input: str) -> int:
        return len(input)

    async def second(input: int) -> int:
        return input * 2

    async def third(input: int) -> bool:
        return input > 5

    pipeline = node(first).next(second).next(third)

    assert await pipeline.feed("hello") is True


@mark.asyncio
async def test_exception_handling():
    from pype.error import PypelineError

    async def first(input: int) -> int:
        return input

    async def second(input: int) -> int:
        _ = input
        raise ValueError("second")

    async def third(input: int) -> int:
        return input

    pipeline = node(first).next(second).next(third)

    with raises(PypelineError) as exc_info:
        await pipeline.feed(3)

    assert exc_info.value.node_name == "second"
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

    pipeline = node(first).next(second)
    state = State()

    def run_pipeline():
        asyncio.run(pipeline.feed(state))

    with ThreadPoolExecutor(max_workers=10) as executor:
        futures = [executor.submit(run_pipeline) for _ in range(1000)]
        for future in futures:
            future.result()

    assert state.counter.value == 2000


@mark.asyncio
async def test_already_has_next():
    async def first(input: int) -> int:
        return input

    async def second(input: int) -> int:
        return input

    async def second_again(input: int) -> int:
        return input

    first_node = node(first)
    first_node.next(second)

    with raises(NodeAlreadyHasNextError) as exc_info:
        first_node.next(second_again)

    assert exc_info.value.node_name == "first"
    assert exc_info.value.current_next_name == "second"
    assert exc_info.value.next_name == "second_again"
