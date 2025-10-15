from typing import assert_type

import pytest

from chorey import Branch, Step, step


def test_immutability():
    async def a(_: int) -> int: ...

    original_branch = Branch(
        steps=[
            step(a, name="a"),
            step(a, name="b"),
        ]
    )
    copied_branch = original_branch.copy_with(
        steps=[
            step(a, name="a"),
            step(a, name="b"),
            step(a, name="c"),
        ]
    )

    assert copied_branch is not original_branch
    assert copied_branch.steps is not original_branch.steps
    assert len(original_branch.steps) == 2
    assert len(copied_branch.steps) == 3


@pytest.mark.asyncio
async def test_run_single():
    async def a(input: int) -> int:
        return input + 1

    async def b(input: int) -> int:
        return input * 2

    branch = Branch[int, int, tuple[int, int]](steps=[step(a, name="a"), step(b, name="b")])

    assert await branch.feed(5) == (6, 10)


@pytest.mark.asyncio
async def test_run_chain():
    async def a(input: int) -> int:
        return input + 1

    async def b(input: int) -> int:
        return input * 2

    async def c(input: int) -> float:
        return input / 3.0

    async def d(input: tuple[int, float]) -> bool:
        return input[0] > input[1]

    pipeline = (
        step(a)
        .branch(
            step(b),
            step(c),
        )
        .merge(d)
    )

    assert await pipeline.feed(5) is True  # (5 + 1) * 2 > (5 + 1) / 3.0

    # Step[first input, input to the last, output]
    assert_type(pipeline, Step[int, tuple[int, float], bool])
