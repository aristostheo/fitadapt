"""Portfolio deployment: real API and same-origin static frontend."""
from pathlib import Path

from fastapi.staticfiles import StaticFiles

from fitadapt.api.app import create_app

app = create_app()
app.mount(
    "/",
    StaticFiles(directory=Path(__file__).resolve().parents[1] / "web" / "dist", html=True),
    name="web",
)
