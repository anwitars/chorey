from dataclasses import dataclass, field
from typing import Any, Generic, Protocol, TypeVar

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

    func: NodeFunc[Input, Output]
    _previous: "Node[Any, Input, FirstInput] | None" = field(default=None, init=False)

    def __call__(self, input: Input) -> Output:
        """
        Calls the node's function with the given input and returns the output.
        """

        return self.func(input)

    def feed(self, input: FirstInput) -> Output:
        """
        Feeds the input through the chain of nodes, starting from the first node to the current one.
        """

        if self._previous is not None:
            intermediate = self._previous.feed(input)
            return self(intermediate)
        else:
            return self(input)  # type: ignore

    def next(self, func: NodeFunc[Output, R]) -> "Node[Output, R, FirstInput]":
        """
        Chains a new node to the current one, creating a new node that takes the output of the current node
        as its input.
        """

        next_node = Node(func)
        next_node._previous = self
        return next_node


def node(func: NodeFunc[Input, Output]) -> Node[Input, Output, Input]:
    """
    Sets up the initial node in the processing pipeline.
    """

    return Node(func)


@node
def first_node(input: str) -> int:
    print(f"First node received input: {input}")
    return len(input)


@first_node.next
def second_node(input: int) -> float:
    print(f"Second node received input: {input}")
    return input * 2.5


@second_node.next
def third_node(input: float) -> str:
    print(f"Third node received input: {input}")
    return f"Final output: {input}"


if __name__ == "__main__":
    result = third_node.feed("Hello, World!")
    print(result)
