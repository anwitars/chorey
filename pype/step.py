from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Final, Generic, TypeVar, TypeVarTuple, overload

from pype._types import Feeder, FirstInput, Input, Output, StepFunc
from pype.error import PypelineError, StepAlreadyHasNextError
from pype.utils import get_step_func_name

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
class Step(Generic[FirstInput, Input, Output], Feeder[FirstInput, Input, Output]):
    """
    Represents a step in a processing pipeline that mutates the data it receives.
    Each step is linked to its previous one to allow chaining of operations.

    Note:
        The reason why backward linkage is used is to ensure that the first input type is preserved
        throughout the chain of steps.
    """

    func: Final[StepFunc[Input, Output]]
    """ The function that the step will execute. """

    name: Final[str]
    """ The name of the step, either given or derived from the function name. """

    description: Final[str | None] = None
    """
    An optional description of what the step does. Will be displayed in the graph output.
    """

    _previous: "Feeder[FirstInput, Input, Any] | None" = field(default=None, init=False)
    """
    A reference to the previous step in the chain. None if this is the first step.
    """

    _next_name: str | None = field(default=None, init=False)
    """
    The name of the next step in the chian. Only used to prevent multiple next steps from being added.
    """

    async def __call__(self, input: Input) -> Output:
        """
        Calls the step's function with the given input and returns the output.
        """

        try:
            return await self.func(input)
        except Exception as e:
            raise PypelineError(step=self, original_exception=e, input=input) from e

    async def feed(self, input: FirstInput) -> Output:
        """
        Feeds the input through the chain of steps, starting from the first step to the current one.
        """

        if self._previous is not None:
            intermediate = await self._previous.feed(input)
            return await self(intermediate)
        else:
            return await self(input)  # type: ignore

    def next(
        self,
        func: StepFunc[Output, R],
        /,
        *,
        description: str | None = None,
        name: str | None = None,
    ) -> "Step[FirstInput, Output, R]":
        """
        Chains a new step to the current one, creating a new step that takes the output of the current step
        as its input.
        """

        next_step = step(func, description=description, name=name)
        next_step._previous = self
        self._handle_next_name(next_step)

        return next_step

    @overload
    def branch(
        self,
        a: "Step[Output, Any, A]",
    ) -> "Branch[FirstInput, Output, A]": ...

    @overload
    def branch(
        self,
        a: "Step[Output, Any, A]",
        b: "Step[Output, Any, B]",
    ) -> "Branch[FirstInput, Output, A, B]": ...

    @overload
    def branch(
        self,
        a: "Step[Output, Any, A]",
        b: "Step[Output, Any, B]",
        c: "Step[Output, Any, C]",
    ) -> "Branch[FirstInput, Output, A, B, C]": ...

    @overload
    def branch(
        self,
        a: "Step[Output, Any, A]",
        b: "Step[Output, Any, B]",
        c: "Step[Output, Any, C]",
        d: "Step[Output, Any, D]",
    ) -> "Branch[FirstInput, Output, A, B, C, D]": ...

    @overload
    def branch(
        self,
        a: "Step[Output, Any, A]",
        b: "Step[Output, Any, B]",
        c: "Step[Output, Any, C]",
        d: "Step[Output, Any, D]",
        e: "Step[Output, Any, E]",
    ) -> "Branch[FirstInput, Output, A, B, C, D, E]": ...

    def branch(self, *args: "Step"):  # type: ignore
        from pype.branch import Branch

        branch = Branch(steps=list(args))
        branch._previous = self
        return branch

    def _handle_next_name(self, next: "Step") -> None:
        if self._next_name is not None:
            raise StepAlreadyHasNextError(self.name, self._next_name, next.name)

        self._next_name = next.name


def step(
    func: StepFunc[Input, Output],
    /,
    *,
    description: str | None = None,
    name: str | None = None,
) -> Step[Input, Input, Output]:
    """
    Sets up the initial step in the processing pipeline.
    """

    return Step(func, description=description, name=name or get_step_func_name(func))
