"""GitHub release metadata for the auto-updater: versions, assets and what is trusted.

Release JSON comes from the network and is untrusted: only stable releases of ``UPDATE_REPO`` are
accepted, and only assets whose download URL points into that release of that repository.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import cast

UPDATE_REPO = "I1Kuz/qurator-reformer"
LATEST_RELEASE_API = f"https://api.github.com/repos/{UPDATE_REPO}/releases/latest"
RELEASES_PAGE = f"https://github.com/{UPDATE_REPO}/releases"
SUMS_NAME = "SHA256SUMS.txt"
SIGNATURE_NAME = f"{SUMS_NAME}.sig"

MAX_INSTALLER_BYTES = 4 * 1024**3
MAX_SUMS_BYTES = 64 * 1024
MAX_SIGNATURE_BYTES = 4 * 1024
MAX_NOTES_CHARS = 20_000

_VERSION_RE = re.compile(r"^v?(\d{1,4})\.(\d{1,4})\.(\d{1,4})$")
_INSTALLER_RE = re.compile(r"^BS-RoFormer-Infer-Studio-v(\d{1,4}\.\d{1,4}\.\d{1,4})-Setup-win64\.exe$")
_SUM_LINE_RE = re.compile(r"^([0-9a-fA-F]{64})\s+\*?(\S.*?)\s*$")

Version = tuple[int, int, int]


def parse_version(text: str) -> Version | None:
    match = _VERSION_RE.match(text)
    if match is None:
        return None
    major, minor, patch = (int(g) for g in match.groups())
    return major, minor, patch


def is_newer(candidate: Version, current: Version) -> bool:
    return candidate > current


@dataclass(frozen=True, slots=True)
class ReleaseAsset:
    name: str
    url: str
    size: int


@dataclass(frozen=True, slots=True)
class ReleaseInfo:
    version: Version
    tag: str
    notes: str
    page_url: str
    installer: ReleaseAsset | None
    sums: ReleaseAsset | None
    signature: ReleaseAsset | None

    @property
    def version_text(self) -> str:
        return ".".join(str(p) for p in self.version)


def _asset(raw: object, tag: str) -> ReleaseAsset | None:
    if not isinstance(raw, dict):
        return None
    data = cast(dict[str, object], raw)
    name, url, size = data.get("name"), data.get("browser_download_url"), data.get("size")
    if not isinstance(name, str) or not isinstance(url, str) or not isinstance(size, int) or isinstance(size, bool):
        return None
    if url != f"https://github.com/{UPDATE_REPO}/releases/download/{tag}/{name}" or size <= 0:
        return None
    return ReleaseAsset(name=name, url=url, size=size)


def _pick_assets(
    raw_assets: object, tag: str, version: Version
) -> tuple[ReleaseAsset | None, ReleaseAsset | None, ReleaseAsset | None]:
    """Returns the installer, SHA256SUMS.txt and its signature."""
    installer: ReleaseAsset | None = None
    sums: ReleaseAsset | None = None
    signature: ReleaseAsset | None = None
    items = cast(list[object], raw_assets) if isinstance(raw_assets, list) else []
    for raw in items:
        asset = _asset(raw, tag)
        if asset is None:
            continue
        match = _INSTALLER_RE.match(asset.name)
        if match is not None and parse_version(match.group(1)) == version and asset.size <= MAX_INSTALLER_BYTES:
            installer = asset
        elif asset.name == SUMS_NAME and asset.size <= MAX_SUMS_BYTES:
            sums = asset
        elif asset.name == SIGNATURE_NAME and asset.size <= MAX_SIGNATURE_BYTES:
            signature = asset
    return installer, sums, signature


def parse_release(raw: object) -> ReleaseInfo | None:
    """Parses GitHub's 'latest release' JSON; None for drafts, pre-releases and malformed data."""
    if not isinstance(raw, dict):
        return None
    data = cast(dict[str, object], raw)
    if data.get("draft") is not False or data.get("prerelease") is not False:
        return None
    tag = data.get("tag_name")
    version = parse_version(tag) if isinstance(tag, str) else None
    if not isinstance(tag, str) or version is None:
        return None
    body = data.get("body")
    notes = body[:MAX_NOTES_CHARS] if isinstance(body, str) else ""
    html_url = data.get("html_url")
    page_url = html_url if isinstance(html_url, str) and html_url.startswith(f"{RELEASES_PAGE}/") else RELEASES_PAGE
    installer, sums, signature = _pick_assets(data.get("assets"), tag, version)
    return ReleaseInfo(
        version=version,
        tag=tag,
        notes=notes,
        page_url=page_url,
        installer=installer,
        sums=sums,
        signature=signature,
    )


def parse_sums(text: str) -> dict[str, str]:
    """Parses SHA256SUMS.txt ('<hex>  <name>' per line) into {name: lowercase hex}."""
    sums: dict[str, str] = {}
    for line in text.splitlines():
        match = _SUM_LINE_RE.match(line.strip())
        if match is not None:
            sums[match.group(2)] = match.group(1).lower()
    return sums
