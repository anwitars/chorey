from dataclasses import dataclass, field
from typing import assert_type

import pytest

from pype.context import PypelineContext
from pype.step import Step, step
from pype.utils import get_input_output_type_from_step, get_type_name_for_display


class TestGetInputOutputTypeFromStep:
    def test_ok(self):
        async def a(_: str) -> float: ...

        input, output = get_input_output_type_from_step(step(a))

        assert input == str
        assert output == float

    def test_missing_arg_type(self):
        async def a(_) -> float: ...

        with pytest.raises(TypeError, match="must have a type-annotated first parameter"):
            get_input_output_type_from_step(step(a))

    def test_missing_return_type(self):
        async def a(_: int): ...

        with pytest.raises(TypeError, match="must have a return type annotation"):
            get_input_output_type_from_step(step(a))


def test_get_type_name_for_display():
    assert get_type_name_for_display(int) == "int"

    # generics
    assert get_type_name_for_display(list[list[int]]) == "list[list[int]]"

    # special cases
    assert get_type_name_for_display(type(None)) == "None"

    # for PypelineContext, we only care about the data type
    assert get_type_name_for_display(PypelineContext[set[bool], int]) == "set[bool]"


@pytest.mark.asyncio
async def test_pypeline_context():
    @dataclass
    class Context:
        # just to have some context data
        id: str = field(default="example")

    async def a(input: PypelineContext[str, Context]) -> PypelineContext[int, Context]:
        data, ctx = input.parts

        assert ctx.id == "example"

        return input.with_data(len(data))

    async def b(input: PypelineContext[int, Context]) -> float:
        data, ctx = input.parts

        assert ctx.id == "example"

        return data / 2.0

    pipeline = step(a).next(b)

    result = await pipeline.feed(PypelineContext(data="hello", context=Context(id="example")))

    assert result == 2.5
    assert_type(pipeline, Step[PypelineContext[str, Context], PypelineContext[int, Context], float])
