from pytest import raises

from pype.node import Node, NodeAlreadyHasNextError, node


def _multiply_by_two(input: int) -> int:
    return input * 2


def test_basic():
    step = Node(_multiply_by_two)
    assert step(3) == 6


def test_decorator():
    step = node(_multiply_by_two)
    assert step(4) == 8

    @node
    def step(input: int) -> int:
        return input + 3

    assert step(4) == 7


def test_feed():
    @node
    def first(input: str) -> int:
        return len(input)

    @first.next
    def second(input: int) -> int:
        return input * 2

    @second.next
    def third(input: int) -> bool:
        return input > 5

    assert first.feed("hello") == 5
    assert second.feed("hello") == 10
    assert third.feed("hello") is True


def test_feed_pure_functions():
    def first(input: str) -> int:
        return len(input)

    def second(input: int) -> int:
        return input * 2

    def third(input: int) -> bool:
        return input > 5

    pipeline = node(first).next(second).next(third)

    assert pipeline.feed("hello") is True


def test_exception_handling():
    from pype.error import PypelineError

    def first(input: int) -> int:
        return input

    def second(input: int) -> int:
        _ = input
        raise ValueError("second")

    def third(input: int) -> int:
        return input

    pipeline = node(first).next(second).next(third)

    with raises(PypelineError) as exc_info:
        pipeline.feed(3)

    assert exc_info.value.node_name == "second"
    assert exc_info.value.input == 3

    assert isinstance(exc_info.value.original_exception, ValueError)
    assert exc_info.value.original_exception.args[0] == "second"


def test_multithreading():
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

    def first(input: State) -> State:
        time.sleep(0.001)  # Simulate some processing delay
        input.counter.increment()
        return input

    def second(input: State) -> State:
        time.sleep(0.001)  # Simulate some processing delay
        input.counter.increment()
        return input

    pipeline = node(first).next(second)
    state = State()

    with ThreadPoolExecutor(max_workers=5) as executor:
        futures = [executor.submit(pipeline.feed, state) for _ in range(1000)]
        for future in futures:
            future.result()

    assert state.counter.value == 2000


def test_already_has_next():
    def first(input: int) -> int:
        return input

    def second(input: int) -> int:
        return input

    def second_again(input: int) -> int:
        return input

    first_node = node(first)
    first_node.next(second)

    with raises(NodeAlreadyHasNextError) as exc_info:
        first_node.next(second_again)

    assert exc_info.value.node_name == "first"
    assert exc_info.value.current_next_name == "second"
    assert exc_info.value.next_name == "second_again"
