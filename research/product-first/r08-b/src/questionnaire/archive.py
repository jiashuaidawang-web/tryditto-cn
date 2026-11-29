"""Per-run archives. Fixed report paths are only a latest index."""

from __future__ import annotations

import json
from pathlib import Path


class ArchiveError(RuntimeError):
    pass


def _write(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(payload, str):
        path.write_text(payload, encoding="utf-8")
    else:
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def archive_run(run_root: Path, run_id: str, documents: dict, index_dir: Path | None = None) -> Path:
    """Write one immutable run directory. A second call with the same id fails.

    index_dir receives copies marked as the latest index. Existing run directories
    are not opened for writing.
    """
    if not run_id or "/" in run_id or run_id in {".", ".."}:
        raise ArchiveError("run id is not a single directory name")
    destination = run_root / run_id
    if destination.exists():
        raise ArchiveError(f"run already archived: {run_id}")
    destination.mkdir(parents=True)
    for name, payload in documents.items():
        if "/" in name or name in {".", ".."}:
            raise ArchiveError(f"document name is not a file name: {name}")
        _write(destination / name, payload)
    _write(destination / "archive-manifest.json", {
        "runId": run_id,
        "role": "IMMUTABLE_RUN_RECORD",
        "files": sorted(documents),
    })
    if index_dir is not None:
        for name, payload in documents.items():
            _write(index_dir / name, payload)
        _write(index_dir / "latest-run.json", {
            "latestRunId": run_id,
            "role": "LATEST_INDEX_NOT_THE_HISTORICAL_RECORD",
        })
    return destination
