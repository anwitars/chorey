import asyncio
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Generic, TypeVar, TypeVarTuple

from pype._types import Feeder, FirstInput, Input, NodeFunc, Output

if TYPE_CHECKING:
    from pype.node import Node

OrderedOutcomes = TypeVarTuple("OrderedOutcomes")
R = TypeVar("R")


@dataclass
class Branch(Generic[FirstInput, Input, *OrderedOutcomes], Feeder[FirstInput, Input, tuple[*OrderedOutcomes]]):
    nodes: list["Node[Input, Any, Any]"] = field(default_factory=list)

    _previous: Feeder[FirstInput, Input, Any] | None = field(default=None, init=False)

    async def __call__(self, input: Input) -> tuple[*OrderedOutcomes]:
        results = await asyncio.gather(*(node.feed(input) for node in self.nodes))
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
        func: NodeFunc[Input, Output],
        /,
        *,
        name: str | None = None,
    ) -> "Branch[FirstInput, Input, *OrderedOutcomes, Output]":
        from pype.node import node

        _node = node(func, name=name)
        self.nodes.append(_node)
        return self  # type: ignore

    def merge(
        self,
        func: NodeFunc[tuple[*OrderedOutcomes], R],
        /,
        *,
        name: str | None = None,
        description: str | None = None,
    ) -> "Node[FirstInput, tuple[*OrderedOutcomes], R]":
        from pype.node import node

        _node = node(func, name=name, description=description)
        _node._previous = self  # type: ignore
        return _node  # type: ignore
