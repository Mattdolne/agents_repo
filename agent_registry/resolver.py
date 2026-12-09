"""API local, somente leitura, para descoberta e resolução no Agent Registry."""

import os
import stat
from graphlib import TopologicalSorter
from heapq import heapify, heappop, heappush
from pathlib import Path

from ._provenance import provenance
from .validator import (
    RegistryError,
    _DEFINITIONS,
    _ID,
    _LISTS,
    _VERSION,
    _PathError,
    _ReadLimitError,
    _VersionError,
    _load,
    _read_bytes,
    _redirected,
)


MANIFEST_MAX_BYTES = 1024 * 1024
DEFINITION_MAX_BYTES = 2 * 1024 * 1024

_MESSAGES = {
    "invalid_input": "Entrada inválida para o resolvedor.",
    "invalid_category": "Categoria inválida para o resolvedor.",
    "not_found": "ID não cadastrado na categoria.",
    "incompatible_version": "Versão do manifesto incompatível.",
    "invalid_catalog": "Catálogo inválido.",
    "content_unavailable": "Manifesto ou definição ilegível ou inseguro.",
    "size_limit": "Manifesto ou definição excede o limite de bytes.",
}


class ResolverError(ValueError):
    """Falha de resolução; ``code`` é estável e a mensagem é sanitizada."""

    def __init__(self, code):
        self.code = code
        super().__init__(_MESSAGES[code])


def _local_root(root):
    try:
        if not os.fspath(root):
            raise ValueError
        path = Path(root)
        if os.name == "nt" and path.anchor.startswith("\\\\"):
            raise ValueError
        info = path.lstat()
        if _redirected(info) or not stat.S_ISDIR(info.st_mode):
            raise ValueError
        canonical = path.resolve(strict=True)
        if os.name != "nt" or not canonical.anchor.startswith("\\\\"):
            return canonical
    except (OSError, RuntimeError, TypeError, ValueError):
        pass
    raise ResolverError("invalid_input")


def _category(category):
    if not isinstance(category, str) or category not in _DEFINITIONS:
        raise ResolverError("invalid_category")


def _query(category, component_id):
    _category(category)
    if not isinstance(component_id, str) or not _ID.fullmatch(component_id):
        raise ResolverError("invalid_input")


def _load_manifest(root, manifest_limit):
    try:
        return _load(root, manifest_limit)
    except _ReadLimitError:
        reason = "size_limit"
    except _PathError:
        reason = "content_unavailable"
    except _VersionError:
        reason = "incompatible_version"
    except (RegistryError, RecursionError):
        reason = "invalid_catalog"
    raise ResolverError(reason)


def _catalog(root):
    root = _local_root(root)
    catalog, graphs, manifest = _load_manifest(root, MANIFEST_MAX_BYTES)
    return root, catalog, graphs, {"registry.json": manifest}


def _definition(root, relative):
    try:
        raw = _read_bytes(root, relative, relative, DEFINITION_MAX_BYTES)
        return raw, raw.decode("utf-8")
    except _ReadLimitError:
        reason = "size_limit"
    except (_PathError, OSError, UnicodeError):
        reason = "content_unavailable"
    raise ResolverError(reason)


def _metadata(category, entry):
    info = {"category": category, "id": entry["id"], "definition": entry["definition"]}
    info.update({key: list(entry.get(key, [])) for key in _LISTS})
    if category == "roles":
        info["skills"] = list(entry.get("skills", []))
    return info


def _items(catalog, category):
    entries = catalog[category]
    return [_metadata(category, entries[key]) for key in sorted(entries)]


def _entry(catalog, category, component_id):
    entry = catalog[category].get(component_id)
    if entry is None:
        raise ResolverError("not_found")
    return entry


def _result(root, inputs, **fields):
    return {"schema_version": _VERSION, **fields, "provenance": provenance(root, inputs)}


def validate_catalog(root):
    """Valida o manifesto v1 sem limite do resolvedor, descoberta ou proveniência."""
    _load_manifest(_local_root(root), None)
    return {"valid": True, "schema_version": _VERSION}


def discover(root):
    """Lista metadados em todas as categorias, por ID em cada categoria."""
    root, catalog, _, inputs = _catalog(root)
    components = {category: _items(catalog, category) for category in _DEFINITIONS}
    return _result(root, inputs, components=components)


def list_components(root, category):
    """Lista metadados de uma categoria em ordem crescente de ID."""
    _category(category)
    root, catalog, _, inputs = _catalog(root)
    return _result(root, inputs, category=category, components=_items(catalog, category))


def locate(root, category, component_id):
    """Localiza uma entrada pelos metadados, sem expandir suas relações."""
    _query(category, component_id)
    root, catalog, _, inputs = _catalog(root)
    component = _metadata(category, _entry(catalog, category, component_id))
    return _result(root, inputs, component=component)


def _dependency_order(graph, component_id):
    # Restringe o grafo canônico à clausura transitiva da entrada consultada.
    subset = {}
    pending = list(graph[component_id])
    while pending:
        candidate = pending.pop()
        if candidate not in subset:
            subset[candidate] = graph[candidate]
            pending.extend(graph[candidate])

    sorter = TopologicalSorter(subset)
    sorter.prepare()
    ready = list(sorter.get_ready())
    heapify(ready)
    while ready:
        candidate = heappop(ready)
        yield candidate
        sorter.done(candidate)
        for available in sorter.get_ready():
            heappush(ready, available)


def resolve(root, category, component_id, *, include_markdown=False):
    """Expande dependências e Skills diretas; opcionalmente lê só a definição consultada."""
    _query(category, component_id)
    if not isinstance(include_markdown, bool):
        raise ResolverError("invalid_input")
    root, catalog, graphs, inputs = _catalog(root)
    entry = _entry(catalog, category, component_id)
    fields = {
        "component": _metadata(category, entry),
        "dependencies": [
            _metadata(category, catalog[category][key])
            for key in _dependency_order(graphs[category], component_id)
        ],
    }
    if category == "roles":
        fields["skills"] = [
            _metadata("skills", catalog["skills"][key]) for key in entry.get("skills", [])
        ]
    if include_markdown:
        definition = entry["definition"]
        raw, fields["markdown"] = _definition(root, definition)
        inputs[definition] = raw
    return _result(root, inputs, **fields)
