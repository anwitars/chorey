import asyncio
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Generic, TypeVar, TypeVarTuple

from pype._types import Feeder, FirstInput, Input, Output, StepFunc

if TYPE_CHECKING:
    from pype.step import Step

OrderedOutcomes = TypeVarTuple("OrderedOutcomes")
R = TypeVar("R")


@dataclass
class Branch(Generic[FirstInput, Input, *OrderedOutcomes], Feeder[FirstInput, Input, tuple[*OrderedOutcomes]]):
    steps: list["Step[Input, Any, Any]"] = field(default_factory=list)

    _previous: Feeder[FirstInput, Input, Any] | None = field(default=None, init=False)

    async def __call__(self, input: Input) -> tuple[*OrderedOutcomes]:
        results = await asyncio.gather(*(step.feed(input) for step in self.steps))
        return tuple(results)  # type: ignore

    async def feed(
        self,
        input: FirstInput,
    ) -> tuple[*OrderedOutcomes]:
        if self._previous is not None:
            intermediate = await self._previous.feed(input)
            return await self(intermediate)
        else:
            return await self(input)  # type: ignore

    def add(
        self,
        func: StepFunc[Input, Output],
        /,
        *,
        name: str | None = None,
    ) -> "Branch[FirstInput, Input, *OrderedOutcomes, Output]":
        from pype.step import step

        _step = step(func, name=name)
        self.steps.append(_step)
        return self  # type: ignore

    def merge(
        self,
        func: StepFunc[tuple[*OrderedOutcomes], R],
        /,
        *,
        name: str | None = None,
        description: str | None = None,
    ) -> "Step[FirstInput, tuple[*OrderedOutcomes], R]":
        from pype.step import step

        _step = step(func, name=name, description=description)
        _step._previous = self  # type: ignore
        return _step  # type: ignore
