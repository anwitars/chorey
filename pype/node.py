from dataclasses import dataclass, field
from typing import Any, Awaitable, Callable, Final, Generic, Protocol, TypeVar, overload

from pype.error import PypelineError
from pype.utils import get_node_func_name, get_node_name


class NodeAlreadyHasNextError(Exception):
    """
    Exception raised when trying to add a next node to a node that already has one.
    """

    node_name: str
    current_next_name: str
    next_name: str

    def __init__(self, node_name: str, current_next_name: str, next_name: str) -> None:
        super().__init__(
            f"'{next_name}' cannot be set as next node for '{node_name}' because it already has "
            f"'{current_next_name}' as next node."
        )

        self.node_name = node_name
        self.current_next_name = current_next_name
        self.next_name = next_name


Input = TypeVar("Input", contravariant=True)
Output = TypeVar("Output", covariant=True)
FirstInput = TypeVar("FirstInput", contravariant=True)

T = TypeVar("T")
R = TypeVar("R")


class NodeFunc(Protocol[Input, Output]):
    """
    Describes a function that takes an input of type `Input` and returns an output of type `Output`.
    """

    def __call__(self, input: Input) -> Awaitable[Output]: ...


@dataclass
class Node(Generic[Input, Output, FirstInput]):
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

    _previous: "Node[Any, Input, FirstInput] | None" = field(default=None, init=False)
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

    @overload
    def next(
        self,
        func: NodeFunc[Output, R],
        /,
        *,
        description: str | None = None,
        name: str | None = None,
    ) -> "Node[Output, R, FirstInput]": ...

    @overload
    def next(
        self,
        func: None = None,
        /,
        *,
        description: str | None = None,
        name: str | None = None,
    ) -> Callable[["NodeFunc[Output, R]"], "Node[Output, R, FirstInput]"]: ...

    def next(
        self,
        func: NodeFunc[Output, R] | None = None,
        /,
        *,
        description: str | None = None,
        name: str | None = None,
    ) -> (
        "Node[Output, R, FirstInput]"
        | Callable[["NodeFunc[Output, R]"], "Node[Output, R, FirstInput]"]
    ):
        """
        Chains a new node to the current one, creating a new node that takes the output of the current node
        as its input.
        """

        if func is None:

            def wrapper(
                f: NodeFunc[Output, R],
            ) -> "Node[Output, R, FirstInput]":

                next_node = node(f, description=description, name=name)
                next_node._previous = self
                self._handle_next_name(next_node)

                return next_node

            return wrapper

        next_node = node(func, description=description, name=name)
        next_node._previous = self
        self._handle_next_name(next_node)

        return next_node

    def _handle_next_name(self, next: "Node") -> None:
        next_name = get_node_name(next)

        if self._next_name is not None:
            raise NodeAlreadyHasNextError(
                get_node_name(self), self._next_name, next_name
            )

        self._next_name = next_name


@overload
def node(
    func: NodeFunc[Input, Output],
    /,
    *,
    description: str | None = None,
    name: str | None = None,
) -> Node[Input, Output, Input]: ...


@overload
def node(
    func: None = None,
    /,
    *,
    description: str | None = None,
    name: str | None = None,
) -> Callable[[NodeFunc[Input, Output]], Node[Input, Output, Input]]: ...


def node(
    func: NodeFunc[Input, Output] | None = None,
    /,
    *,
    description: str | None = None,
    name: str | None = None,
) -> (
    Node[Input, Output, Input]
    | Callable[[NodeFunc[Input, Output]], Node[Input, Output, Input]]
):
    """
    Sets up the initial node in the processing pipeline.
    """

    if func is None:

        def wrapper(f: NodeFunc[Input, Output]) -> Node[Input, Output, Input]:
            return Node(f, description=description, name=name or get_node_func_name(f))

        return wrapper

    return Node(func, description=description, name=name or get_node_func_name(func))
