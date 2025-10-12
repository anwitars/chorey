from typing import Awaitable, Protocol, TypeVar

FirstInput = TypeVar("FirstInput", contravariant=True)
Input = TypeVar("Input", contravariant=True)
Output = TypeVar("Output", covariant=True)


class StepFunc(Protocol[Input, Output]):
    """
    An asynchronous function that takes an input of type `Input` and produces an output of type `Output`.
    """

    def __call__(self, input: Input) -> Awaitable[Output]: ...


class Feeder(Protocol[FirstInput, Input, Output]):
    async def __call__(self, input: Input) -> Output:
        """
        Processes an input of type `Input` and produces an output of type `Output`.
        """

        ...

    async def feed(self, input: FirstInput) -> Output:
        """
        Feeds a chain of Feeders starting from an initial input of type `FirstInput`
        and produces an output of type `Output`.
        """

        ...
