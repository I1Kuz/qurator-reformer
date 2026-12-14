"""Two processes (e.g. two Windows users) downloading the same model into one shared store."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import textwrap
from pathlib import Path

from app.models.contracts import (
    SCHEMA_VERSION,
    ArtifactSpec,
    AudioContractSpec,
    DeviceSupportSpec,
    IntegrityLevel,
    ModelSource,
    ModelSpec,
)

PAYLOAD = b"shared-weights-" * 4096

_CHILD = textwrap.dedent(
    """
    import json, sys, time
    from pathlib import Path
    from app.inference.artifacts import ArtifactStore
    from app.models.contracts import ModelSpec

    root, spec_file, payload_file, counter, go = (Path(a) for a in sys.argv[1:6])

    def _download(_urls, dest, _cb):
        with counter.open("a", encoding="utf-8") as fh:
            fh.write("x\\n")
        time.sleep(0.5)  # keep the lock long enough for the other process to contend
        dest.write_bytes(payload_file.read_bytes())

    spec = ModelSpec.from_dict(json.loads(spec_file.read_text(encoding="utf-8")))
    store = ArtifactStore(root, legacy_cache_dirs=[], downloader=_download)
    deadline = time.monotonic() + 30
    while not go.exists() and time.monotonic() < deadline:
        time.sleep(0.01)
    res = store.resolve(spec, offline_mode=False)
    print(json.dumps({"weights": str(res.primary_weights)}))
    """
)


def _spec() -> ModelSpec:
    return ModelSpec(
        schema_version=SCHEMA_VERSION,
        id="demucs.shared_test",
        revision="1.0.0",
        name="Shared",
        architecture="htdemucs",
        backend_id="demucs_infer",
        source=ModelSource.BUILTIN,
        integrity_level=IntegrityLevel.SHA256,
        stems=("vocals",),
        derived_outputs=(),
        audio_contract=AudioContractSpec(native_sample_rate=44100, canonical_channels=2, supported_channels=("stereo",)),
        device_support=DeviceSupportSpec(supports_cuda=True, supports_cpu=True),
        parameter_schema={},
        presets=(),
        measured_benchmarks=(),
        artifacts=(
            ArtifactSpec(
                role="weights",
                filename="w.th",
                size_bytes=len(PAYLOAD),
                sha256=hashlib.sha256(PAYLOAD).hexdigest(),
                provider="t",
                urls=("https://example.invalid/w.th",),
            ),
        ),
    )


def test_two_processes_download_shared_model_once(tmp_path: Path) -> None:
    root = tmp_path / "shared" / "artifact_store"
    spec_file = tmp_path / "spec.json"
    _ = spec_file.write_text(json.dumps(_spec().to_dict()), encoding="utf-8")
    payload_file = tmp_path / "payload.bin"
    _ = payload_file.write_bytes(PAYLOAD)
    counter = tmp_path / "downloads.txt"
    go = tmp_path / "go"
    script = tmp_path / "child.py"
    _ = script.write_text(_CHILD, encoding="utf-8")
    src_dir = Path(__file__).resolve().parent.parent / "src"
    env = {**os.environ, "PYTHONPATH": str(src_dir), "LOCALAPPDATA": str(tmp_path / "appdata")}
    args = [sys.executable, str(script), str(root), str(spec_file), str(payload_file), str(counter), str(go)]
    procs = [
        subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env, cwd=str(tmp_path))
        for _ in range(2)
    ]
    _ = go.write_text("go", encoding="utf-8")
    outputs = [p.communicate(timeout=120) for p in procs]
    for p, (out, err) in zip(procs, outputs, strict=True):
        assert p.returncode == 0, err
        assert json.loads(out.strip().splitlines()[-1])["weights"].endswith("w.th")
    assert counter.read_text(encoding="utf-8").count("x") == 1
    rev = root / "demucs_infer" / "demucs.shared_test" / "1.0.0"
    assert (rev / ".ready.json").is_file()
    assert (rev / "w.th").read_bytes() == PAYLOAD
