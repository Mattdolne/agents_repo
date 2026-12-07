"""Compara insumos já lidos com objetos Git locais, sem consultar o índice."""

import os
import re
import shutil
import stat
import subprocess
from pathlib import Path, PureWindowsPath

from .validator import _redirected


_OID = re.compile(rb"(?:[0-9a-f]{40}|[0-9a-f]{64})")
_TIMEOUT = 3  # segundos por subprocesso
_WINDOWS = os.name == "nt"
_GIT_FAILURES = (OSError, RuntimeError, ValueError, subprocess.SubprocessError)
_DRIVE_LETTER = re.compile(r"[A-Za-z]:")
_LOCAL_DRIVE_TYPES = (2, 3, 5, 6)  # Removível, fixa, óptica e RAM.


def _windows_drive_type(anchor):
    try:
        from ctypes import c_uint, c_wchar_p, windll

        get_drive_type = windll.kernel32.GetDriveTypeW
        get_drive_type.argtypes = (c_wchar_p,)
        get_drive_type.restype = c_uint
        return get_drive_type(anchor)
    except (ImportError, AttributeError, OSError):
        return 0  # DRIVE_UNKNOWN


def _git_executable():
    if _WINDOWS:
        # Não usar a busca implícita do Windows pelo diretório corrente.
        for directory in os.environ.get("PATH", "").split(";"):
            path = PureWindowsPath(directory)
            # is_absolute() também aceita UNC e caminhos de dispositivo.
            if not path.is_absolute() or not _DRIVE_LETTER.fullmatch(path.drive):
                continue
            if _windows_drive_type(path.anchor) not in _LOCAL_DRIVE_TYPES:
                continue
            candidate = str(path / "git.exe")
            if os.path.isfile(candidate):
                return candidate
        return None
    executable = shutil.which("git")
    return str(Path(executable).absolute()) if executable else None


def _git_reader(root):
    marker = (root / ".git").lstat()
    if _redirected(marker) or not (stat.S_ISDIR(marker.st_mode) or stat.S_ISREG(marker.st_mode)):
        return None
    executable = _git_executable()
    if executable is None:
        return None
    env = {key: value for key, value in os.environ.items() if not key.upper().startswith("GIT_")}
    env.update(
        GIT_CONFIG_NOSYSTEM="1",
        GIT_CONFIG_GLOBAL=os.devnull,
        GIT_OPTIONAL_LOCKS="0",
        GIT_TERMINAL_PROMPT="0",
        GIT_ALLOW_PROTOCOL="",
        GIT_PROTOCOL_FROM_USER="0",
    )
    command = [
        executable,
        "--git-dir=.git",
        "--no-lazy-fetch",
        "--no-replace-objects",
        "--literal-pathspecs",
    ]

    def run(*args):
        return subprocess.run(
            [*command, *args], cwd=root, env=env, shell=False, check=True,
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            timeout=_TIMEOUT,
        ).stdout

    return run


def _matches(run, commit, path, raw):
    # -l verifica o tamanho no banco de objetos antes de solicitar qualquer
    # blob; só lemos blobs regulares com o mesmo tamanho dos bytes limitados.
    record = run("ls-tree", "-lz", f"{commit}^{{commit}}", "--", path)
    if not record:
        return False
    header, tab, name = record.partition(b"\t")
    mode, kind, oid, size = header.split()
    if not tab or name != path.encode("ascii") + b"\0" or not _OID.fullmatch(oid):
        raise ValueError
    if mode not in (b"100644", b"100755") or kind != b"blob":
        return False
    if not size.isdigit():  # Git pode informar BAD para um objeto ausente.
        raise ValueError
    return int(size) == len(raw) and run("cat-file", "blob", oid.decode("ascii")) == raw


def _state(run, commit, inputs):
    state = "matches_commit"
    for path, raw in inputs.items():
        try:
            if not _matches(run, commit, path, raw):
                return "working_copy"
        except _GIT_FAILURES:
            state = "unavailable"
    return state


def provenance(root, inputs):
    result = {"commit": None, "state": "unavailable"}
    try:
        run = _git_reader(root)
        if run is None:
            return result
        top, sha = run("rev-parse", "--show-toplevel", "HEAD").splitlines()
        if not _OID.fullmatch(sha) or Path(os.fsdecode(top)).resolve(strict=True) != root:
            return result
        commit = result["commit"] = sha.decode("ascii")
        result["state"] = _state(run, commit, inputs)
    except _GIT_FAILURES:
        pass  # Falhas do Git não impedem usar o catálogo local.
    return result
