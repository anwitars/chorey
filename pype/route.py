from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Callable, TypeVar

from pype._types import Feeder, FirstInput, Input, Output
from pype.mixins import BranchableMixin, NextableMixin, RoutableMixin

if TYPE_CHECKING:
    from pype.step import Step

A = TypeVar("A")
B = TypeVar("B")
C = TypeVar("C")
D = TypeVar("D")
E = TypeVar("E")
T = TypeVar("T")


@dataclass
class Route(
    NextableMixin[FirstInput, Input, Output],
    BranchableMixin[FirstInput, Input, Output],
    RoutableMixin[FirstInput, Input, Output],
    Feeder[FirstInput, Input, Output],
):
    choices: list["Step[Input, Any, Any]"] = field(default_factory=list)
    selector: Callable[[Input], int] = field(default=lambda _: 0)

    _previous: Feeder[FirstInput, Input, Any] | None = field(default=None, init=False)

    async def __call__(self, input: Input) -> Output:
        index = self.selector(input)
        if index < 0 or index >= len(self.choices):
            raise IndexError(f"Selector returned out-of-bounds index {index} for choices of length {len(self.choices)}")

        step = self.choices[index]
        return await step.feed(input)

    async def feed(
        self,
        input: FirstInput,
    ) -> Output:
        if self._previous is not None:
            intermediate = await self._previous.feed(input)
            return await self(intermediate)
        else:
            return await self(input)  # type: ignore
