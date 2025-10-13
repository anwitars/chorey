from dataclasses import dataclass, field
from typing import Any, Final, TypeVar

from pype._types import Feeder, FirstInput, Input, Output, StepFunc
from pype.error import PypelineError
from pype.mixins import BranchableMixin, NextableMixin, RoutableMixin
from pype.utils import get_step_func_name

R = TypeVar("R")


@dataclass
class Step(
    RoutableMixin[FirstInput, Input, Output],
    BranchableMixin[FirstInput, Input, Output],
    NextableMixin[FirstInput, Input, Output],
    Feeder[FirstInput, Input, Output],
):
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
