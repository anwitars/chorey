from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Final, Generic, TypeVar, TypeVarTuple, overload

from pype._types import Feeder, FirstInput, Input, NodeFunc, Output
from pype.error import NodeAlreadyHasNextError, PypelineError
from pype.utils import get_node_func_name

if TYPE_CHECKING:
    from pype.branch import Branch

T = TypeVar("T")
R = TypeVar("R")
Tv = TypeVarTuple("Tv")

A = TypeVar("A")
B = TypeVar("B")
C = TypeVar("C")
D = TypeVar("D")
E = TypeVar("E")


@dataclass
class Node(Generic[FirstInput, Input, Output], Feeder[FirstInput, Input, Output]):
    """
    Represents a node in a processing pipeline that mutates the data it receives.
    Each node is linked to its previous one to allow chaining of operations.

    Note:
        The reason why backward linkage is used is to ensure that the first input type is preserved
        throughout the chain of nodes.
    """

    func: Final[NodeFunc[Input, Output]]
    """ The function that the node will execute. """

    name: Final[str]
    """ The name of the node, either given or derived from the function name. """

    description: Final[str | None] = None
    """
    An optional description of what the node does. Will be displayed in the graph output.
    """

    _previous: "Feeder[FirstInput, Input, Any] | None" = field(default=None, init=False)
    """
    A reference to the previous node in the chain. None if this is the first node.
    """

    _next_name: str | None = field(default=None, init=False)
    """
    The name of the next node in the chian. Only used to prevent multiple next nodes from being added.
    """

    async def __call__(self, input: Input) -> Output:
        """
        Calls the node's function with the given input and returns the output.
        """

        try:
            return await self.func(input)
        except Exception as e:
            raise PypelineError(node=self, original_exception=e, input=input) from e

    async def feed(self, input: FirstInput) -> Output:
        """
        Feeds the input through the chain of nodes, starting from the first node to the current one.
        """

        if self._previous is not None:
            intermediate = await self._previous.feed(input)
            return await self(intermediate)
        else:
            return await self(input)  # type: ignore

    def next(
        self,
        func: NodeFunc[Output, R],
        /,
        *,
        description: str | None = None,
        name: str | None = None,
    ) -> "Node[FirstInput, Output, R]":
        """
        Chains a new node to the current one, creating a new node that takes the output of the current node
        as its input.
        """

        next_node = node(func, description=description, name=name)
        next_node._previous = self
        self._handle_next_name(next_node)

        return next_node

    @overload
    def branch(
        self,
        a: "Node[Output, Any, A]",
    ) -> "Branch[FirstInput, Output, A]": ...

    @overload
    def branch(
        self,
        a: "Node[Output, Any, A]",
        b: "Node[Output, Any, B]",
    ) -> "Branch[FirstInput, Output, A, B]": ...

    @overload
    def branch(
        self,
        a: "Node[Output, Any, A]",
        b: "Node[Output, Any, B]",
        c: "Node[Output, Any, C]",
    ) -> "Branch[FirstInput, Output, A, B, C]": ...

    @overload
    def branch(
        self,
        a: "Node[Output, Any, A]",
        b: "Node[Output, Any, B]",
        c: "Node[Output, Any, C]",
        d: "Node[Output, Any, D]",
    ) -> "Branch[FirstInput, Output, A, B, C, D]": ...

    @overload
    def branch(
        self,
        a: "Node[Output, Any, A]",
        b: "Node[Output, Any, B]",
        c: "Node[Output, Any, C]",
        d: "Node[Output, Any, D]",
        e: "Node[Output, Any, E]",
    ) -> "Branch[FirstInput, Output, A, B, C, D, E]": ...

    def branch(self, *args: "Node"):  # type: ignore
        from pype.branch import Branch

        branch = Branch(nodes=list(args))
        branch._previous = self
        return branch

    def _handle_next_name(self, next: "Node") -> None:
        if self._next_name is not None:
            raise NodeAlreadyHasNextError(self.name, self._next_name, next.name)

        self._next_name = next.name


def node(
    func: NodeFunc[Input, Output],
    /,
    *,
    description: str | None = None,
    name: str | None = None,
) -> Node[Input, Input, Output]:
    """
    Sets up the initial node in the processing pipeline.
    """

    return Node(func, description=description, name=name or get_node_func_name(func))
