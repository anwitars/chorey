from dataclasses import dataclass, field
from typing import Any, Callable, Final, Generic, Protocol, TypeVar, overload

from pype.error import PypelineError

Input = TypeVar("Input", contravariant=True)
Output = TypeVar("Output", covariant=True)
FirstInput = TypeVar("FirstInput", contravariant=True)

T = TypeVar("T")
R = TypeVar("R")


class NodeFunc(Protocol[Input, Output]):
    """
    Describes a function that takes an input of type `Input` and returns an output of type `Output`.
    """

    def __call__(self, input: Input) -> Output: ...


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

    description: Final[str | None] = None
    """
    An optional description of what the node does. Will be displayed in the graph output.
    """

    _previous: "Node[Any, Input, FirstInput] | None" = field(default=None, init=False)
    """
    A reference to the previous node in the chain. None if this is the first node.
    """

    def __call__(self, input: Input) -> Output:
        """
        Calls the node's function with the given input and returns the output.
        """

        try:
            return self.func(input)
        except Exception as e:
            raise PypelineError(node=self, original_exception=e, input=input) from e

    def feed(self, input: FirstInput) -> Output:
        """
        Feeds the input through the chain of nodes, starting from the first node to the current one.
        """

        if self._previous is not None:
            intermediate = self._previous.feed(input)
            return self(intermediate)
        else:
            return self(input)  # type: ignore

    @overload
    def next(
        self,
        func: NodeFunc[Output, R],
        /,
        *,
        description: str | None = None,
    ) -> "Node[Output, R, FirstInput]": ...

    @overload
    def next(
        self,
        func: None = None,
        /,
        *,
        description: str | None = None,
    ) -> Callable[["NodeFunc[Output, R]"], "Node[Output, R, FirstInput]"]: ...

    def next(
        self,
        func: NodeFunc[Output, R] | None = None,
        /,
        *,
        description: str | None = None,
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
                next_node = Node(f, description=description)
                next_node._previous = self
                return next_node

            return wrapper

        next_node = Node(func, description=description)
        next_node._previous = self
        return next_node


@overload
def node(
    func: NodeFunc[Input, Output],
    /,
    *,
    description: str | None = None,
) -> Node[Input, Output, Input]: ...


@overload
def node(
    func: None = None,
    /,
    *,
    description: str | None = None,
) -> Callable[[NodeFunc[Input, Output]], Node[Input, Output, Input]]: ...


def node(
    func: NodeFunc[Input, Output] | None = None,
    /,
    *,
    description: str | None = None,
) -> (
    Node[Input, Output, Input]
    | Callable[[NodeFunc[Input, Output]], Node[Input, Output, Input]]
):
    """
    Sets up the initial node in the processing pipeline.
    """

    if func is None:

        def wrapper(f: NodeFunc[Input, Output]) -> Node[Input, Output, Input]:
            return Node(f, description=description)

        return wrapper

    return Node(func, description=description)
