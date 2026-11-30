"""Run from repository root after changing contracts or API routes."""
import json
from pathlib import Path

from engine.contracts import Telemetry
from services.api.app.main import create_app

directory = Path("contracts")
directory.mkdir(exist_ok=True)
for name, schema in [("telemetry.schema.json", Telemetry.model_json_schema()),
                     ("openapi.json", create_app().openapi())]:
    (directory / name).write_text(json.dumps(schema, indent=2) + "\n", encoding="utf-8")
