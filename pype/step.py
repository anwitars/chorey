import asyncio
from dataclasses import dataclass, field
from typing import Any, Final, Self, TypeVar

from pype._types import Feeder, FirstInput, Input, Output, StepFunc
from pype.error import PypelineError, UnreachableCodeReachedError
from pype.mixins import BranchableMixin, NextableMixin, RoutableMixin
from pype.utils import get_step_func_name

R = TypeVar("R")


# TODO: use pydantic to validate invalid configuration
# it would be safe to use, as validation occurs only at setup time
@dataclass(frozen=True)
class StepRetryConfig:
    max_attempts: int = 1
    delay_seconds: float = 0.0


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

    retry_config: StepRetryConfig | None = field(default=None, init=False)
    """
    Configuration for retrying the step in case of failure.
    Only set if the `retry` method is called.
    """

    _previous: "Feeder[FirstInput, Input, Any] | None" = field(default=None, init=False)
    """
    A reference to the previous step in the chain. None if this is the first step.
    """

    async def __call__(self, input: Input) -> Output:
        """
        Calls the step's function with the given input and returns the output.
        """

        retry_config = self.retry_config or StepRetryConfig()
        for attempt in range(1, retry_config.max_attempts + 1):
            try:
                return await self.func(input)
            except Exception as e:
                if attempt == retry_config.max_attempts:
                    raise PypelineError(step=self, original_exception=e, input=input) from e
                else:
                    if retry_config.delay_seconds > 0:
                        await asyncio.sleep(retry_config.delay_seconds)

        raise UnreachableCodeReachedError()

    async def feed(self, input: FirstInput) -> Output:
        """
        Feeds the input through the chain of steps, starting from the first step to the current one.
        """

        if self._previous is not None:
            intermediate = await self._previous.feed(input)
            return await self(intermediate)
        else:
            return await self(input)  # type: ignore

    def retry(
        self,
        max_attempts: int = 3,
        delay_seconds: float = 1.0,
    ) -> Self:
        self.retry_config = StepRetryConfig(
            max_attempts=max_attempts,
            delay_seconds=delay_seconds,
        )
        return self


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
