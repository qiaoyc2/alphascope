"""Store engine state and M6 reports beneath a private, run-scoped directory."""

from __future__ import annotations

import os
import re
from pathlib import Path
from tempfile import NamedTemporaryFile

from pydantic import TypeAdapter

from financial_research_agent.agent.report import ResearchReport
from financial_research_agent.agent.report_export import export_research_report
from financial_research_agent.agent.runner import ResearchRun
from financial_research_agent.models import ResearchState


_SNAPSHOT = TypeAdapter(ResearchRun | ResearchState)
_ID = re.compile(r"[0-9a-f]{32}")


class RunArtifacts:
    def __init__(self, root: Path):
        self.root = root.resolve()

    def _file(self, run_id: str, name: str) -> Path:
        if _ID.fullmatch(run_id) is None:
            raise ValueError("Invalid artifact run ID.")
        destination = self.root / run_id / name
        if destination.resolve() != destination:
            raise ValueError("Invalid artifact reference.")
        return destination

    def write_state(self, run_id: str, state: ResearchRun | ResearchState) -> None:
        destination = self._file(run_id, "state.json")
        destination.parent.mkdir(parents=True, exist_ok=True)
        temporary = None
        try:
            with NamedTemporaryFile(mode="wb", dir=destination.parent, delete=False) as stream:
                temporary = Path(stream.name)
                stream.write(state.model_dump_json().encode("utf-8"))
            os.replace(temporary, destination)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)

    def state(self, run_id: str) -> ResearchRun | ResearchState | None:
        path = self._file(run_id, "state.json")
        try:
            return _SNAPSHOT.validate_json(path.read_bytes())
        except FileNotFoundError:
            return None

    def write_report(self, run_id: str, report: ResearchReport) -> str:
        for fmt in ("md", "json"):
            path = self._file(run_id, f"alphascope-{report.report_id.hex}.{fmt}")
            export_research_report(report, path.parent, format=fmt, overwrite=True)
        return report.report_id.hex

    def read_report(self, run_id: str, report_id: str, fmt: str) -> str:
        if fmt not in {"md", "json"} or _ID.fullmatch(report_id) is None:
            raise ValueError("Invalid report reference.")
        return self._file(run_id, f"alphascope-{report_id}.{fmt}").read_text(encoding="utf-8")
