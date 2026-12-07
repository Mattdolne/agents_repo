"""Validação local do contrato estrutural e semântico do Agent Registry v1."""

import json
import re
import stat
from graphlib import CycleError, TopologicalSorter
from pathlib import Path


_VERSION = "1"
_ID = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
_SLUG = r"[a-z0-9][a-z0-9_-]*"
_DEFINITIONS = {
    "roles": rf"agents/{_SLUG}\.md",
    "skills": rf"skills/{_SLUG}/SKILL\.md",
    "workflows": rf"workflows/{_SLUG}\.md",
}
_LISTS = ("depends_on", "requirements", "restrictions")
_DEVICE = re.compile(r"con|prn|aux|nul|(?:com|lpt)[0-9]")


class RegistryError(ValueError):
    """O primeiro erro do catálogo, com a localização do dado inválido."""


class _VersionError(RegistryError):
    pass


class _PathError(RegistryError):
    pass


class _ReadLimitError(RegistryError):
    pass


def _json_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise RegistryError(f"registry.json: chave JSON repetida: {key!r}")
        obj[key] = value
    return obj


def _invalid_constant(value):
    raise RegistryError(f"registry.json: constante inválida em JSON: {value}")


def _object(obj, field, required, optional=()):
    if not isinstance(obj, dict):
        raise RegistryError(f"{field}: esperado objeto")
    for key in required:
        if key not in obj:
            raise RegistryError(f"{field}.{key}: campo obrigatório")
    extra = obj.keys() - set(required) - set(optional)
    if extra:
        raise RegistryError(f"{field}: campo desconhecido: {min(extra)!r}")


def _array(value, field):
    if not isinstance(value, list):
        raise RegistryError(f"{field}: esperado array")
    return value


def _id(value, field):
    if not isinstance(value, str) or not _ID.fullmatch(value):
        raise RegistryError(f"{field}: esperado ID no formato 'a-z0-9' separado por hífens")


def _ids(value, field):
    seen = set()
    for index, item in enumerate(_array(value, field)):
        _id(item, f"{field}[{index}]")
        if item in seen:
            raise RegistryError(f"{field}[{index}]: ID repetido: {item!r}")
        seen.add(item)


def _redirected(info):
    return stat.S_ISLNK(info.st_mode) or (
        getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    )


def _local_file(root, relative, field):
    """Recebe apenas segmentos já validados; nunca segue redirecionamentos."""
    parts = relative.split("/")
    path = root
    for index, part in enumerate(parts):
        if _DEVICE.fullmatch(part.split(".")[0]):
            raise RegistryError(f"{field}: segmento reservado: {part!r}")
        path = path / part
        prefix = "/".join(parts[:index + 1])
        try:
            info = path.lstat()
        except OSError as exc:
            reason = "caminho inexistente" if isinstance(exc, FileNotFoundError) else "caminho inacessível"
            raise _PathError(f"{field}: {reason}: {prefix!r}") from exc
        if _redirected(info):
            raise _PathError(f"{field}: link ou ponto de nova análise não permitido: {prefix!r}")
        predicate, expected = (
            (stat.S_ISREG, "arquivo regular") if index == len(parts) - 1
            else (stat.S_ISDIR, "diretório")
        )
        if not predicate(info.st_mode):
            raise _PathError(f"{field}: esperado {expected}: {prefix!r}")
    try:
        canonical = path.resolve(strict=True)
    except (OSError, RuntimeError) as exc:
        raise _PathError(f"{field}: não foi possível resolver {relative!r}") from exc
    # Exige a mesma localização canônica, inclusive para o diretório da categoria.
    if canonical != path:
        raise _PathError(f"{field}: resolução fora do caminho autorizado: {relative!r}")
    return canonical


def _read_bytes(root, relative, field, limit=None):
    path = _local_file(root, relative, field)
    if limit is None:
        return path.read_bytes()
    # Sem leitura antecipada: o teto inclui só um byte para detectar excesso.
    with path.open("rb", buffering=0) as stream:
        data = bytearray()
        while len(data) <= limit:
            chunk = stream.read(min(64 * 1024, limit + 1 - len(data)))
            if not chunk:
                return bytes(data)
            data.extend(chunk)
    raise _ReadLimitError(f"{field}: limite de bytes excedido")


def _entries(data, root):
    catalog = {}
    for category, pattern in _DEFINITIONS.items():
        entries = catalog[category] = {}
        optional = (*_LISTS, "skills") if category == "roles" else _LISTS
        for index, entry in enumerate(_array(data[category], category)):
            field = f"{category}[{index}]"
            _object(entry, field, ("id", "definition"), optional)
            entry_id = entry["id"]
            _id(entry_id, f"{field}.id")
            if entry_id in entries:
                raise RegistryError(f"{field}.id: ID já cadastrado em {category}: {entry_id!r}")
            definition = entry["definition"]
            field = f"{category}[{entry_id}]"
            if not isinstance(definition, str) or not re.fullmatch(pattern, definition):
                raise RegistryError(f"{field}.definition: caminho inválido para {category}: {definition!r}")
            for key in optional:
                if key in entry:
                    _ids(entry[key], f"{field}.{key}")
            _local_file(root, definition, f"{field}.definition")
            entries[entry_id] = entry
    return catalog


def _relations(catalog):
    graphs = {}
    for category, entries in catalog.items():
        graph = graphs[category] = {}
        for entry_id, entry in entries.items():
            dependencies = entry.get("depends_on", [])
            for dependency in dependencies:
                if dependency not in entries:
                    raise RegistryError(f"{category}[{entry_id}].depends_on: ID ausente em {category}: {dependency!r}")
            graph[entry_id] = dependencies
            if category == "roles":
                for skill in entry.get("skills", []):
                    if skill not in catalog["skills"]:
                        raise RegistryError(f"roles[{entry_id}].skills: ID ausente em skills: {skill!r}")
        try:
            TopologicalSorter(graph).prepare()
        except CycleError as exc:
            cycle = " -> ".join(exc.args[1])
            raise RegistryError(f"{category}.depends_on: ciclo: {cycle}") from exc
    return graphs


def _load(root, manifest_limit=None):
    try:
        raw = _read_bytes(root, "registry.json", "registry.json", manifest_limit)
        data = json.loads(
            raw.decode("utf-8").replace("\r\n", "\n").replace("\r", "\n"),
            object_pairs_hook=_json_object,
            parse_constant=_invalid_constant,
        )
    except RegistryError:
        raise
    except OSError as exc:
        raise _PathError(f"registry.json: não foi possível ler o JSON: {exc}") from exc
    except (ValueError, RecursionError) as exc:
        raise RegistryError(f"registry.json: não foi possível ler o JSON: {exc}") from exc
    _object(data, "registry", ("schema_version", *_DEFINITIONS))
    if data["schema_version"] != _VERSION:
        raise _VersionError(f"schema_version: esperado {_VERSION!r}, recebido {data['schema_version']!r}")
    catalog = _entries(data, root)
    return catalog, _relations(catalog), raw


def validate(root):
    """Valida registry.json sob uma raiz local confiável; lança RegistryError."""
    try:
        root = Path(root).resolve(strict=True)
    except (OSError, RuntimeError) as exc:
        raise RegistryError("raiz: não foi possível resolver a raiz do repositório") from exc
    _load(root)
