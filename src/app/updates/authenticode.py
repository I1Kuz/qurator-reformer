"""Authenticode check of a downloaded installer before it is run.

The installer is accepted only with a valid Windows signature whose signer certificate has the
pinned common name. Releases are signed through SignPath's free open-source program, whose
certificates are issued to the SignPath Foundation. Uses Windows PowerShell's
Get-AuthenticodeSignature (WinVerifyTrust); the file path is passed via an environment variable,
never inside the command text. The Security module is imported by its full path under $PSHOME and
no other module cmdlets are used: when the app (or CI) runs from a PowerShell 7 session, PSModulePath
points at PS7 modules that Windows PowerShell 5.1 cannot load.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from app.core.logging import get_logger

logger = get_logger(__name__)
TRUSTED_SIGNER_CN = "SignPath Foundation"

_SCRIPT = (
    "$ErrorActionPreference = 'Stop'; "
    "Import-Module ($PSHOME + '\\Modules\\Microsoft.PowerShell.Security\\Microsoft.PowerShell.Security.psd1'); "
    "$s = Get-AuthenticodeSignature -LiteralPath $env:BSR_SIGNATURE_PATH; "
    "$subject = if ($s.SignerCertificate) { $s.SignerCertificate.Subject } else { '' }; "
    "[Console]::Out.Write([string]$s.Status + [char]10 + [string]$subject)"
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
    status, sep, subject = res.stdout.partition("\n")
    if res.returncode != 0 or not sep or not status.strip():
        logger.warning("Signature check failed (exit %d): %s", res.returncode, res.stderr.strip()[:2000])
        return None
    return SignatureInfo(status=status.strip(), subject=subject.strip())
