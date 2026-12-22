"""Release signature: RSA check in the app, and the owner's PowerShell scripts that make the key and sign."""

from __future__ import annotations

import base64
import os
import subprocess
import sys
from pathlib import Path

from app.updates.signing import verify_signature

_REPO = Path(__file__).resolve().parent.parent
_SCRIPTS = _REPO / "scripts"

# Made with openssl and a throwaway key (the private half was never stored in the repository).
_SUMS = b"ab" * 32 + b"  BS-RoFormer-Infer-Studio-v1.2.0-Setup-win64.exe\r\n"
_MODULUS = "c7800030d350af5e4d558a08a213657b833e0b4d14ead4a3a7359af43e068e162ff16757149d6a226d40bdf8ef4e835daa1c92773aa0a66bc15b0056768a5322b0003d16a57a063e3284d71f922dae33063639ebcb852aa51758d8f9bbe76416d420832c8fc553a047e9f672a61a28a1fd76d228f13263a3608aa1a1413d2dad809f0800f12f476fe840415413b8e95677af54f0f41079dd4f053bb5d5e64914b0e422a9f12a94e5a588728824ad724e39e737937a3d9ebed4b166a434c11c99f09db4f0cc6258b58f87885c6656b84dbeb5d7266119bb4812e0fe6c29408296463b88ad0fab07302a7d0d023cafb38a4fd750773988b60f149ae8a1f11135495b5f57b376ba19c9f8a0ae1c2cfdbb8476ac5337fc7e5395660d8a0179b31d57be207bd103e76987cb7eb648e399d93444aff5557ce01848bab8ece5a795fb8ceb5df65b78f67066be94f9b10cee8b3ecc5a87403ed393de4a79d413b6e4cada28449a10a74f7c8dc52414bb0355f4ad07db135026d63392b05fe057954a761d"
_SIGNATURE = b"HUf+Pjjm8AxQLFGmx3y3x3Hp7xvB4BT33M8+HW/eoThcciM0xa3bVCYAky9eSYaTOzQKaYRJ9oGs5rNMMzH+yXb93uwB6GJG/koTNChviFuQ+Z8G/lVcvlzPSnTcglZ9q9gHlY86EJE+P04RlBNwdlrhWJPhBCa7Hv1SeyRgK0brTzakA1RNXUKLybEeff0yw4/B8W1fLy6c3lztAjssxx+9kxXXAqYeyTTESpPpcDxURR5fhIxtnJkRLggLYyynaj1bZQi5YfN2/dCxfA1X6IlYVP2kTZP42kPnkZANkG5fY1tNnV7u1Hq8Cqr0vhwKxbY6re1tqJbu2935h92zEOQUqy1+DX8Hb4ESG2RQHa2CygKA3JkmuBLikxgurrKXOXXTyvM139PZurO86PoGmCdfxw3+wMcPcndNCExVLAkdqsoBGqYDPM4X6tdj/s+IEvIeZfY/1PlZ582wtZeZZbVfooZEA09dRDBCI10d0HvKZgWf0eMKrInLJ8nXF33o"


def test_signature_made_by_openssl_is_accepted() -> None:
    assert verify_signature(_SUMS, _SIGNATURE, _MODULUS)
    assert verify_signature(_SUMS, _SIGNATURE + b"\r\n", _MODULUS)


def test_changed_data_signature_or_key_is_rejected() -> None:
    raw = base64.b64decode(_SIGNATURE)
    flipped = base64.b64encode(raw[:-1] + bytes([raw[-1] ^ 1]))
    other_key = _MODULUS[:-4] + ("0001" if _MODULUS[-4:] != "0001" else "0003")
    assert not verify_signature(_SUMS.replace(b"ab", b"cd", 1), _SIGNATURE, _MODULUS)
    assert not verify_signature(_SUMS + b"\n", _SIGNATURE, _MODULUS)
    assert not verify_signature(_SUMS, flipped, _MODULUS)
    assert not verify_signature(_SUMS, _SIGNATURE, other_key)


def test_malformed_signatures_are_rejected_without_errors() -> None:
    size = len(_MODULUS) // 2
    n = int(_MODULUS, 16)
    raw = base64.b64decode(_SIGNATURE)
    not_reduced = int.from_bytes(raw) + n  # same value mod n, but not a canonical signature
    bad: list[bytes] = [b"", b"not base64!", b"\xff\xfe", base64.b64encode(b"\x00" * size), base64.b64encode(b"\x00" + raw)]
    bad += [base64.b64encode(raw[:-1]), base64.b64encode(not_reduced.to_bytes(size + 1))]
    for sig in bad:
        assert not verify_signature(_SUMS, sig, _MODULUS), sig[:40]


def test_missing_or_weak_key_trusts_nothing() -> None:
    for key in ("", "zz", "1", "ff" * 128):  # no key yet, not hex, trivial, 1024 bits
        assert not verify_signature(_SUMS, _SIGNATURE, key), key[:10]


def _run(script: str, *args: str, key: str | None = None) -> subprocess.CompletedProcess[str]:
    root = os.environ.get("SYSTEMROOT", r"C:\Windows")
    exe = Path(root) / "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe"
    env = {k: v for k, v in os.environ.items() if k.upper() not in ("PSMODULEPATH", "UPDATE_SIGNING_KEY")}
    if key is not None:
        env["UPDATE_SIGNING_KEY"] = key
    return subprocess.run(
        [str(exe), "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", str(_SCRIPTS / script), *args],
        capture_output=True, text=True, env=env, timeout=120, check=False,
    )


def _new_key(key_file: Path, backup: Path, *extra: str) -> subprocess.CompletedProcess[str]:
    return _run("new_update_key.ps1", "-KeyFile", str(key_file), "-BackupFile", str(backup), "-SkipGitHub", *extra)


def _modulus(key_file: Path) -> str:
    return key_file.read_text(encoding="utf-8").split('UPDATE_KEY_MODULUS = "', 1)[1].split('"', 1)[0]


def test_owner_scripts_make_a_key_and_a_signature_the_app_accepts(tmp_path: Path) -> None:
    if sys.platform != "win32":
        return
    key_file, backup, sums = tmp_path / "update_key.py", tmp_path / "backup.xml", tmp_path / "SHA256SUMS.txt"
    _ = key_file.write_text('"""Doc."""\n\nUPDATE_KEY_MODULUS = ""\n', encoding="utf-8")
    _ = sums.write_bytes(_SUMS)
    made = _new_key(key_file, backup)
    assert made.returncode == 0, made.stderr
    private = backup.read_text(encoding="utf-8")
    assert "<D>" in private
    secret = private.split("<D>", 1)[1].split("</D>", 1)[0]
    assert secret not in made.stdout + made.stderr + key_file.read_text(encoding="utf-8")
    assert len(_modulus(key_file)) * 4 == 3072

    signed = _run("sign_release.ps1", "-SumsFile", str(sums), "-KeyFile", str(key_file), key=private)
    assert signed.returncode == 0, signed.stderr
    signature = (tmp_path / "SHA256SUMS.txt.sig").read_bytes()
    assert sums.read_bytes() == _SUMS
    assert verify_signature(_SUMS, signature, _modulus(key_file))
    assert not verify_signature(_SUMS, signature, _MODULUS)


def test_key_is_reused_from_backup_and_never_replaced_silently(tmp_path: Path) -> None:
    if sys.platform != "win32":
        return
    key_file, backup = tmp_path / "update_key.py", tmp_path / "backup.xml"
    _ = key_file.write_text('UPDATE_KEY_MODULUS = ""\n', encoding="utf-8")
    assert _new_key(key_file, backup).returncode == 0
    first, private = _modulus(key_file), backup.read_bytes()
    assert _new_key(key_file, backup).returncode == 0  # run again, e.g. after the GitHub step failed
    assert (_modulus(key_file), backup.read_bytes()) == (first, private)
    other = tmp_path / "other.xml"
    refused = _new_key(key_file, other)
    assert refused.returncode != 0 and _modulus(key_file) == first
    assert not other.exists()
    assert _new_key(key_file, other, "-Replace").returncode == 0
    assert _modulus(key_file) != first


def test_private_key_is_not_written_inside_the_repository(tmp_path: Path) -> None:
    if sys.platform != "win32":
        return
    key_file, inside = tmp_path / "update_key.py", _REPO / "update-key-test.xml"
    _ = key_file.write_text('UPDATE_KEY_MODULUS = ""\n', encoding="utf-8")
    try:
        assert _new_key(key_file, inside).returncode != 0
        assert not inside.exists() and _modulus(key_file) == ""
    finally:
        inside.unlink(missing_ok=True)


def test_release_is_not_signed_without_the_matching_key(tmp_path: Path) -> None:
    if sys.platform != "win32":
        return
    key_file, backup, sums = tmp_path / "update_key.py", tmp_path / "backup.xml", tmp_path / "SHA256SUMS.txt"
    _ = key_file.write_text('UPDATE_KEY_MODULUS = ""\n', encoding="utf-8")
    _ = sums.write_bytes(_SUMS)
    assert _new_key(key_file, backup).returncode == 0
    private = backup.read_text(encoding="utf-8")
    args = ("-SumsFile", str(sums), "-KeyFile", str(key_file))
    assert _run("sign_release.ps1", *args).returncode != 0  # no GitHub secret
    _ = key_file.write_text(f'UPDATE_KEY_MODULUS = "{_MODULUS}"\n', encoding="utf-8")
    assert _run("sign_release.ps1", *args, key=private).returncode != 0  # the app has another key
    _ = key_file.write_text('UPDATE_KEY_MODULUS = ""\n', encoding="utf-8")
    assert _run("sign_release.ps1", *args, key=private).returncode != 0  # the app has no key
    assert not (tmp_path / "SHA256SUMS.txt.sig").exists()
