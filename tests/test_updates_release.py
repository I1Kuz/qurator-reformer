"""Update check: app version, GitHub release parsing and trust rules for release assets."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from app.core.version import APP_VERSION
from app.updates.release import (
    RELEASES_PAGE,
    UPDATE_REPO,
    is_newer,
    parse_release,
    parse_sums,
    parse_version,
)

_REPO = Path(__file__).resolve().parent.parent
_DL = f"https://github.com/{UPDATE_REPO}/releases/download"


def test_app_version_matches_pyproject() -> None:
    text = (_REPO / "pyproject.toml").read_text(encoding="utf-8")
    match = re.search(r'^version\s*=\s*"([^"]+)"', text, flags=re.MULTILINE)
    assert match is not None
    assert match.group(1) == APP_VERSION
    assert parse_version(APP_VERSION) is not None


def test_parse_version_is_strict() -> None:
    assert parse_version("v1.2.3") == (1, 2, 3)
    assert parse_version("1.10.0") == (1, 10, 0)
    for bad in ("", "1.2", "v1.2.3-beta", "1.2.3.4", "latest", " v1.2.3", "v01.2.3x"):
        assert parse_version(bad) is None, bad


def test_is_newer_compares_numerically() -> None:
    assert is_newer((1, 10, 0), (1, 9, 9))
    assert not is_newer((1, 0, 0), (1, 0, 0))
    assert not is_newer((0, 9, 0), (1, 0, 0))


def _release(tag: str = "v1.2.0", **over: Any) -> dict[str, Any]:
    ver = tag.removeprefix("v")
    setup = f"BS-RoFormer-Infer-Studio-v{ver}-Setup-win64.exe"
    data: dict[str, Any] = {
        "tag_name": tag,
        "draft": False,
        "prerelease": False,
        "body": "## Changes\n- faster",
        "html_url": f"https://github.com/{UPDATE_REPO}/releases/tag/{tag}",
        "assets": [
            {"name": setup, "browser_download_url": f"{_DL}/{tag}/{setup}", "size": 120_000_000},
            {"name": "SHA256SUMS.txt", "browser_download_url": f"{_DL}/{tag}/SHA256SUMS.txt", "size": 300},
            {"name": "SHA256SUMS.txt.sig", "browser_download_url": f"{_DL}/{tag}/SHA256SUMS.txt.sig", "size": 514},
            {"name": f"BS-RoFormer-Infer-Studio-v{ver}-win64-portable.zip", "browser_download_url": f"{_DL}/{tag}/x.zip", "size": 9},
        ],
    }
    data.update(over)
    return data


def test_parse_release_picks_installer_and_sums() -> None:
    info = parse_release(_release())
    assert info is not None
    assert info.version == (1, 2, 0)
    assert info.version_text == "1.2.0"
    assert info.notes == "## Changes\n- faster"
    assert info.page_url.endswith("/releases/tag/v1.2.0")
    assert info.installer is not None and info.installer.name.endswith("-Setup-win64.exe")
    assert info.installer.size == 120_000_000
    assert info.sums is not None and info.sums.name == "SHA256SUMS.txt"
    assert info.signature is not None and info.signature.name == "SHA256SUMS.txt.sig"


def test_parse_release_rejects_drafts_prereleases_and_bad_tags() -> None:
    assert parse_release(_release(draft=True)) is None
    assert parse_release(_release(prerelease=True)) is None
    assert parse_release(_release(tag_name="nightly")) is None
    assert parse_release("not a dict") is None
    assert parse_release({}) is None


def test_assets_from_other_repos_or_tags_are_ignored() -> None:
    data = _release()
    assets: list[dict[str, Any]] = data["assets"]
    assets[0]["browser_download_url"] = "https://evil.example/setup.exe"
    assets[1]["browser_download_url"] = "https://github.com/someone/else/releases/download/v1.2.0/SHA256SUMS.txt"
    assets[2]["browser_download_url"] = "https://github.com/someone/else/releases/download/v1.2.0/SHA256SUMS.txt.sig"
    info = parse_release(data)
    assert info is not None
    assert info.installer is None and info.sums is None and info.signature is None


def test_installer_for_another_version_or_oversized_is_ignored() -> None:
    data = _release()
    assets: list[dict[str, Any]] = data["assets"]
    assets[0]["name"] = "BS-RoFormer-Infer-Studio-v9.9.9-Setup-win64.exe"
    assert (info := parse_release(data)) is not None and info.installer is None
    data = _release()
    data["assets"][0]["size"] = 50 * 1024**3
    assert (info := parse_release(data)) is not None and info.installer is None


def test_untrusted_page_url_falls_back_to_releases_page() -> None:
    info = parse_release(_release(html_url="https://evil.example/"))
    assert info is not None
    assert info.page_url == RELEASES_PAGE


def test_notes_are_truncated() -> None:
    info = parse_release(_release(body="x" * 100_000))
    assert info is not None
    assert len(info.notes) <= 20_000


def test_parse_sums() -> None:
    text = "AB" * 32 + "  BS-Setup.exe\r\n" + "cd" * 32 + " *other.zip\n\ngarbage line\n"
    sums = parse_sums(text)
    assert sums == {"BS-Setup.exe": "ab" * 32, "other.zip": "cd" * 32}
