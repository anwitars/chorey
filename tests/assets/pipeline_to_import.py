from chorey.step import step


async def a(input: int) -> int:
    return input + 1


async def b(input: int) -> int:
    return input * 2


pipeline = step(a).next(b)

not_a_pipeline = 42
