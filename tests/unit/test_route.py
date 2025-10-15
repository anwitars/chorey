from typing import Any, assert_type

import pytest

from chorey import Route, Step, step


@pytest.mark.asyncio
@pytest.mark.parametrize("selected", [-1, 2])
async def test_invalid_selector(selected: int):
    async def a(_: int) -> int: ...
    async def b(_: int) -> int: ...

    route = Route[Any, int, int](
        choices=[step(a), step(b)],
        selector=lambda _: selected,
    )

    with pytest.raises(IndexError):
        await route(5)


@pytest.mark.asyncio
@pytest.mark.parametrize("selected", [0, 1])
async def test_run_single(selected: int):
    async def a(input: int) -> int:
        return input + 1

    async def b(input: int) -> int:
        return input * 2

    route = Route[Any, int, int](
        choices=[
            step(a),
            step(b),
        ],
        # just to see if the input is passed correctly
        selector=lambda x: 0 if x + selected == 2 else 1,
    )

    # just to cover the 'has no previous' statement branch
    result = await route.feed(2)

    if selected == 0:
        assert result == 3
    else:
        assert result == 4


@pytest.mark.asyncio
@pytest.mark.parametrize("selected", [0, 1])
async def test_run_chain(selected: int):
    async def a(input: int) -> int:
        return input + 1

    async def b(input: int) -> bool:
        return input > 2

    async def c(input: int) -> str:
        return str(input)

    async def d(input: bool | str) -> int:
        # return which selected branch was taken
        return 0 if isinstance(input, bool) else 1

    pipeline = (
        step(a)
        .route(
            step(b),
            step(c),
            selector=lambda _: selected,
        )
        .next(d)
    )

    assert await pipeline.feed(2) == selected
    assert_type(pipeline, Step[int, bool | str, int])
