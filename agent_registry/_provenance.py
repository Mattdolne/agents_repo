"""Compara insumos já lidos com objetos Git locais, sem consultar o índice."""

import os
import re
import shutil
import stat
import subprocess
from pathlib import Path

from .validator import _redirected


_OID = re.compile(rb"(?:[0-9a-f]{40}|[0-9a-f]{64})")
_TIMEOUT = 3  # segundos por subprocesso


def _git_reader(root):
    marker = (root / ".git").lstat()
    if _redirected(marker) or not (stat.S_ISDIR(marker.st_mode) or stat.S_ISREG(marker.st_mode)):
        return None
    executable = shutil.which("git.exe" if os.name == "nt" else "git")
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
        str(Path(executable).absolute()),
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


def _matches(run, commit, inputs):
    # -l verifica o tamanho no banco de objetos antes de solicitar qualquer
    # blob; só lemos blobs regulares com o mesmo tamanho dos bytes limitados.
    records = run("ls-tree", "-lz", f"{commit}^{{commit}}", "--", *inputs)
    entries = {}
    for record in records.split(b"\0")[:-1]:
        header, tab, path = record.partition(b"\t")
        mode, kind, oid, size = header.split()
        if not tab or not _OID.fullmatch(oid):
            raise ValueError
        entries[path] = (mode, kind, oid, size)
    if records and not records.endswith(b"\0"):
        raise ValueError

    matches = True
    for path, raw in inputs.items():
        entry = entries.get(path.encode("ascii"))
        if entry is None:
            matches = False
            continue
        mode, kind, oid, size = entry
        if mode not in (b"100644", b"100755") or kind != b"blob":
            matches = False
        elif int(size) != len(raw) or run("cat-file", "blob", oid.decode("ascii")) != raw:
            matches = False
    return matches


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
        result["state"] = "matches_commit" if _matches(run, commit, inputs) else "working_copy"
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError):
        pass  # Falhas do Git não impedem usar o catálogo local.
    return result
