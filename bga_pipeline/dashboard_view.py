"""Render a standalone presentation from previously prepared dashboard data."""

from base64 import b64encode
from importlib.metadata import PackageNotFoundError, version
from math import isfinite
from pathlib import Path

from jinja2 import Environment, FileSystemLoader


ASSETS = Path(__file__).with_name("dashboard")


def _percentage(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if isfinite(number) else None


def _render(template, scripts, styles, report_version, **context):
    """Inline trusted layout assets; escape all sample-supplied text."""
    if report_version is None:
        try:
            report_version = version("bga_pipeline")
        except PackageNotFoundError:
            report_version = "version not recorded"
    env = Environment(loader=FileSystemLoader(ASSETS), autoescape=True)

    def bundle(names):
        return "\n".join((ASSETS / name).read_text(encoding="utf-8") for name in names)

    return env.get_template(template).render(
        version=report_version,
        logo=b64encode((ASSETS / "logo.png").read_bytes()).decode("ascii"),
        css=bundle(("dashboard.css", *styles)),
        javascript=bundle(("figure_export.js", *scripts)),
        **context,
    )


def render_individual(*, report_version=None, **context):
    """Display the existing single-sample sections without external assets."""
    return _render(
        "individual.html", ("individual.js",), ("individual.css",),
        report_version, **context,
    )


def render_dashboard(*, batch_name, report_version=None, **context):
    """Render the multi-sample report."""
    return _render(
        "page.html", ("dashboard.js", "charts.js"), (), report_version,
        batch_name=batch_name,
        quality_values=[
            _percentage(context.get(key))
            for key in ("avg_completeness", "avg_contamination")
        ],
        **context,
    )
