"""Valida os arquivos publicados com Draft 2020-12, sem buscar URIs."""

import json
from pathlib import Path

from jsonschema import Draft202012Validator
from referencing import Registry


def main():
    root = Path(__file__).resolve().parents[1]
    schema = json.loads((root / "schemas/agent-registry-v1.schema.json").read_text(encoding="utf-8"))
    manifest = json.loads((root / "registry.json").read_text(encoding="utf-8"))
    if schema.get("$schema") != Draft202012Validator.META_SCHEMA["$id"]:
        raise ValueError("O schema do catálogo deve declarar Draft 2020-12.")
    Draft202012Validator.check_schema(schema)
    # Registry() não tem recuperador remoto; as referências internas funcionam.
    Draft202012Validator(schema, registry=Registry()).validate(manifest)
    print("Schema Draft 2020-12 e estrutura do manifesto: OK")


if __name__ == "__main__":
    main()
