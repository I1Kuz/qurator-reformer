"""Authenticode check of a downloaded installer before it is run.

The installer is accepted only with a valid Windows signature whose signer certificate has the
pinned common name. Releases are signed through SignPath's free open-source program, whose
certificates are issued to the SignPath Foundation. Uses Windows PowerShell's
Get-AuthenticodeSignature (WinVerifyTrust); the file path is passed via an environment variable,
never inside the command text.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import cast

TRUSTED_SIGNER_CN = "SignPath Foundation"

_SCRIPT = (
    "$ErrorActionPreference = 'Stop'; "
    "$s = Get-AuthenticodeSignature -LiteralPath $env:BSR_SIGNATURE_PATH; "
    "$subject = if ($s.SignerCertificate) { $s.SignerCertificate.Subject } else { '' }; "
    "[Console]::Out.Write((@{ status = [string]$s.Status; subject = [string]$subject } | ConvertTo-Json -Compress))"
)
_CN_RE = re.compile(r'(?:^|,)\s*CN=(?:"((?:[^"]|"")*)"|([^,]*))')


@dataclass(frozen=True, slots=True)
class SignatureInfo:
    status: str
    subject: str


def signer_common_name(subject: str) -> str | None:
    match = _CN_RE.search(subject)
    if match is None:
        return None
    quoted, plain = match.group(1), match.group(2)
    return quoted.replace('""', '"') if quoted is not None else plain.strip()


def is_trusted(info: SignatureInfo | None) -> bool:
    return info is not None and info.status == "Valid" and signer_common_name(info.subject) == TRUSTED_SIGNER_CN


def _powershell() -> Path:
    root = os.environ.get("SYSTEMROOT") or os.environ.get("WINDIR") or r"C:\Windows"
    return Path(root) / "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe"


def read_signature(path: Path) -> SignatureInfo | None:
    """Returns the file's Authenticode status and signer subject; None if it cannot be checked."""
    if sys.platform != "win32":
        return None
    env = dict(os.environ)
    # Started from a PowerShell 7 session, PSModulePath points at PS7 modules, which Windows
    # PowerShell 5.1 cannot load (its cmdlets then "are not recognized"). Without it, 5.1 uses its own.
    _ = env.pop("PSModulePath", None)
    env["BSR_SIGNATURE_PATH"] = str(path)
    try:
        res = subprocess.run(
            [str(_powershell()), "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command", _SCRIPT],
            capture_output=True,
            text=True,
            env=env,
            timeout=120,
            check=False,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if res.returncode != 0:
        return None
    try:
        raw: object = json.loads(res.stdout)
    except ValueError:
        return None
    if not isinstance(raw, dict):
        return None
    data = cast(dict[str, object], raw)
    status, subject = data.get("status"), data.get("subject")
    if not isinstance(status, str) or not isinstance(subject, str):
        return None
    return SignatureInfo(status=status, subject=subject)
