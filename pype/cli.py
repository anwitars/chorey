from pype.step import Step
from pype.utils import MissingFeatureError


def _import_cli_deps():
    try:
        import typer

        return typer
    except ImportError as e:
        raise MissingFeatureError("cli") from e


def _import_pipeline(path: str) -> Step:
    module_path, var_name = path.rsplit(":", 1)
    module = __import__(module_path, fromlist=[var_name])
    var = getattr(module, var_name)
    if not isinstance(var, Step):
        raise TypeError(f"{path} is not a Node instance")

    return var


def cli():
    typer = _import_cli_deps()

    app = typer.Typer(
        name="pype",
        help="A lightweight data processing pipeline library.",
    )

    pipeline = typer.Typer(help="Commands for working with pipelines.")

    @pipeline.command()
    def mermaid(
        pipeline: str = typer.Argument(..., help="The pipeline to visualize."),
    ):
        """
        Generate a Mermaid diagram of the pipeline.
        """

        p = _import_pipeline(pipeline)
        from pype.mermaid import mermaid

        print(mermaid(p))

    app.add_typer(pipeline, name="pipeline")

    app()
