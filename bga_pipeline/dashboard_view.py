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


def render_dashboard(*, batch_name, report_version=None, **context):
    """Inline trusted layout assets; escape all sample-supplied text."""
    if report_version is None:
        try:
            report_version = version("bga_pipeline")
        except PackageNotFoundError:
            report_version = "version not recorded"
    env = Environment(loader=FileSystemLoader(ASSETS), autoescape=True)
    return env.get_template("page.html").render(
        batch_name=batch_name,
        version=report_version,
        logo=b64encode((ASSETS / "logo.png").read_bytes()).decode("ascii"),
        css=(ASSETS / "dashboard.css").read_text(encoding="utf-8"),
        javascript="\n".join(
            (ASSETS / name).read_text(encoding="utf-8")
            for name in ("dashboard.js", "charts.js")
        ),
        quality_values=[
            _percentage(context.get(key))
            for key in ("avg_completeness", "avg_contamination")
        ],
        **context,
    )
