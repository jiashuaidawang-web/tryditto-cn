"""Record the machine that is actually running this phase.

The primary target is a Windows RTX 3070. This probe must not pretend that
machine was measured when it was not.
"""

from __future__ import annotations

import json
import os
import platform
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from relationship_b04.semantic_endpoint import L1_ENV, L2_ENV, NETWORK_SEND_ENABLED, PHASE_A_ENABLED


def _cpu_brand() -> str:
    if platform.system() == "Darwin":
        try:
            return subprocess.check_output(["sysctl", "-n", "machdep.cpu.brand_string"], text=True).strip()
        except (OSError, subprocess.CalledProcessError):
            return platform.processor()
    return platform.processor()


def _torch_status() -> dict:
    try:
        import torch
    except Exception as exc:
        return {"installed": False, "error": type(exc).__name__}
    cuda = bool(torch.cuda.is_available())
    device_count = torch.cuda.device_count() if cuda else 0
    names = []
    memories = []
    if cuda:
        for index in range(device_count):
            names.append(torch.cuda.get_device_name(index))
            memories.append(torch.cuda.get_device_properties(index).total_memory)
    return {
        "installed": True,
        "version": torch.__version__,
        "cudaCompiled": torch.version.cuda,
        "cudaAvailable": cuda,
        "deviceCount": device_count,
        "deviceNames": names,
        "deviceMemoryBytes": memories,
    }


def probe() -> dict:
    memory = None
    if hasattr(os, "sysconf"):
        try:
            memory = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")
        except (OSError, ValueError):
            memory = None
    disk = shutil.disk_usage(Path.home())
    torch_status = _torch_status()
    nvidia = shutil.which("nvidia-smi")
    weight_dir = os.environ.get("DITTO_L1_MODEL_DIR", "").strip()
    bge_dir = os.environ.get("DITTO_L2_MODEL_DIR", "").strip()
    weights_present = bool(weight_dir) and Path(weight_dir).exists()
    bge_present = bool(bge_dir) and Path(bge_dir).exists()
    loadable = torch_status["installed"] and weights_present and os.environ.get(L1_ENV, "").strip() != ""
    return {
        "probedAt": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "role": "AUXILIARY_INTEL_MAC" if platform.system() == "Darwin" and platform.machine() in {"x86_64", "i386"} else platform.system(),
        "primaryEnvironment": "Windows RTX 3070",
        "primaryEnvironmentObserved": False,
        "platform": platform.platform(),
        "machine": platform.machine(),
        "processor": _cpu_brand(),
        "python": sys.version.split()[0],
        "cpuCount": os.cpu_count(),
        "memoryBytes": memory,
        "diskFreeBytes": disk.free,
        "nvidiaSmi": nvidia,
        "cudaAvailable": bool(torch_status.get("cudaAvailable")),
        "torch": torch_status,
        "qwen3EmbeddingWeightsPresent": weights_present,
        "bgeM3WeightsPresent": bge_present,
        "l1EndpointConfigured": bool(os.environ.get(L1_ENV, "").strip()),
        "l2EndpointConfigured": bool(os.environ.get(L2_ENV, "").strip()),
        "phaseAEnabled": PHASE_A_ENABLED,
        "networkSendEnabled": NETWORK_SEND_ENABLED,
        "realEmbeddingCalls": 0,
        "externalModelCalls": 0,
        "loadPeakBytes": None,
        "batchSize": None,
        "inferencePrecision": None,
        "loadDecision": "NOT_AVAILABLE" if not loadable else "READY_FOR_SMALL_BATCH",
        "publishesMatch": False,
    }


def main() -> None:
    print(json.dumps(probe(), ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
