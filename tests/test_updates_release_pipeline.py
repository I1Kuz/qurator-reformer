"""Release pipeline for auto-updates: silent install relaunches the app; the installer is signed.

Inno Setup and GitHub Actions cannot run here, so these check the wiring as text.
"""

from __future__ import annotations

import re
from pathlib import Path

_REPO = Path(__file__).resolve().parent.parent
_ISS = _REPO / "installer" / "setup.iss"
_RELEASE = _REPO / ".github" / "workflows" / "release.yml"


def test_silent_update_relaunches_app_as_the_user() -> None:
    text = _ISS.read_text(encoding="utf-8")
    run = text.split("[Run]", 1)[1].split("\n[", 1)[0]
    lines = [ln for ln in run.splitlines() if ln.startswith("Filename:")]
    relaunch = [ln for ln in lines if "Check: IsUpdateRelaunch" in ln]
    assert len(relaunch) == 1
    assert '"{app}\\{#MyAppExeName}"' in relaunch[0]
    assert "runasoriginaluser" in relaunch[0] and "nowait" in relaunch[0]
    # After the runtime install/re-sync entries, so the app starts with an up-to-date runtime.
    assert lines.index(relaunch[0]) > max(i for i, ln in enumerate(lines) if "install_runtime.ps1" in ln)
    func = re.search(r"function IsUpdateRelaunch\(\).*?\nend;", text, flags=re.DOTALL)
    assert func is not None
    assert "WizardSilent" in func.group(0) and "{param:relaunch|0}" in func.group(0)


def test_release_signs_installer_before_checksums() -> None:
    text = _RELEASE.read_text(encoding="utf-8")
    build = text.index("Build Windows Setup installer")
    sign = text.index("signpath/github-action-submit-signing-request@")
    verify = text.index("Get-AuthenticodeSignature")
    sums = text.index("Generate SHA256SUMS.txt")
    assert build < sign < verify < sums
    # Signing runs only once SignPath is configured, so releases keep working before approval.
    assert text.count("if: ${{ vars.SIGNPATH_ORGANIZATION_ID != '' }}") >= 3
    assert "${{ secrets.SIGNPATH_API_TOKEN }}" in text
