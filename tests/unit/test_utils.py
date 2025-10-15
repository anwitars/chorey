from dataclasses import dataclass, field
from typing import Any, assert_type

import pytest
from pydantic import BaseModel

from chorey.context import ChoreyContext
from chorey.step import Step, step
from chorey.utils import get_input_output_type_from_step, get_type_name_for_display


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


class TestImportPipeline:
    @pytest.mark.asyncio
    async def test_ok(self):
        from chorey.utils import import_pipeline

        pipeline = import_pipeline("tests.assets.pipeline_to_import:pipeline")
        assert await pipeline.feed(3) == 8

    @pytest.mark.parametrize("path", ["", "no_variable", "too:many:colons"])
    def test_invalid_path(self, path: str):
        from chorey.utils import InvalidPipelinePathError, import_pipeline

        with pytest.raises(InvalidPipelinePathError, match="'module.submodule:variable_name'"):
            import_pipeline(path)

    def test_invalid_module(self):
        from chorey.utils import PipelineModuleDoesNotExistError, import_pipeline

        with pytest.raises(PipelineModuleDoesNotExistError, match="'tests.invalid_assets.pipeline_to_import'"):
            import_pipeline("tests.invalid_assets.pipeline_to_import:pipeline")

    def test_invalid_variable(self):
        from chorey.utils import PipelineDoesNotExistError, import_pipeline

        with pytest.raises(PipelineDoesNotExistError, match="'invalid_pipeline'"):
            import_pipeline("tests.assets.pipeline_to_import:invalid_pipeline")

    def test_invalid_var_type(self):
        from chorey.utils import import_pipeline

        with pytest.raises(TypeError, match="'not_a_pipeline' is not a Step instance"):
            import_pipeline("tests.assets.pipeline_to_import:not_a_pipeline")


class TestParseCliInput:
    class Person(BaseModel):
        name: str
        age: int

    @pytest.mark.parametrize(
        ("input_str", "expected"),
        [
            ("42", 42),
            ("3.14", 3.14),
            (1, True),
            (0, False),
            (None, None),
            ("hello", "hello"),
            ("[1, 2, 3]", [1, 2, 3]),
            ('{"key": "value"}', {"key": "value"}),
        ],
    )
    def test_ok(self, input_str: str, expected: Any):
        from chorey.utils import parse_cli_input

        assert parse_cli_input(input_str, type(expected)) == expected

    @pytest.mark.parametrize(
        ("input_str", "to_type", "exc_type"),
        [
            (None, int, TypeError),
            ("not a number", int, ValueError),
            ("not a number", float, ValueError),
            ("not json", Person, TypeError),
            ("not json", dict, ValueError),
        ],
    )
    def test_error(self, input_str: str | None, to_type: type, exc_type: type[Exception]):
        from chorey.utils import parse_cli_input

        with pytest.raises(exc_type):
            parse_cli_input(input_str, to_type)


def test_get_type_name_for_display():
    assert get_type_name_for_display(int) == "int"

    # generics
    assert get_type_name_for_display(list[list[int]]) == "list[list[int]]"

    # special cases
    assert get_type_name_for_display(type(None)) == "None"

    # for ChoreyContext, we only care about the data type
    assert get_type_name_for_display(ChoreyContext[set[bool], int]) == "set[bool]"


@pytest.mark.asyncio
async def test_chorey_context():
    @dataclass
    class Context:
        # just to have some context data
        id: str = field(default="example")

    async def a(input: ChoreyContext[str, Context]) -> ChoreyContext[int, Context]:
        data, ctx = input.parts

        assert ctx.id == "example"

        return input.with_data(len(data))

    async def b(input: ChoreyContext[int, Context]) -> float:
        data, ctx = input.parts

        assert ctx.id == "example"

        return data / 2.0

    pipeline = step(a).next(b)

    result = await pipeline.feed(ChoreyContext(data="hello", context=Context(id="example")))

    assert result == 2.5
    assert_type(pipeline, Step[ChoreyContext[str, Context], ChoreyContext[int, Context], float])


def test_get_first_input_mixin():
    class FirstInputModel:
        pass

    async def a(_: FirstInputModel) -> int: ...
    async def b(_: int) -> int: ...
    async def c(_: int) -> int: ...
    async def d(_: int) -> int: ...
    async def e(_: int) -> int: ...
    async def f(_: int) -> int: ...
    async def g(_: int) -> int: ...
    async def h(_: tuple[int, int]) -> int: ...

    pipeline = (
        step(a)
        .route(
            step(b),
            step(c).next(d),
            selector=lambda _: 0,
        )
        .branch(
            step(e),
            step(f).next(g),
        )
        .merge(h)
    )

    assert pipeline.first_input_type is FirstInputModel
