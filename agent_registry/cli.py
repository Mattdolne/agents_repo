"""Interface de linha de comando local para a API do Agent Registry."""

import argparse
import json
import sys

from . import ResolverError, discover, list_components, resolve, validate_catalog
from ._version import __version__


_CATEGORIES = ("roles", "skills", "workflows")


class _ArgumentParser(argparse.ArgumentParser):
    def error(self, message):
        # O diagnóstico padrão pode repetir argumentos, inclusive caminhos locais.
        super().error("Sintaxe inválida. Consulte --help.")


def _parser(prog):
    parser = _ArgumentParser(
        prog=prog,
        description="Consulta local ao Agent Registry. Use as opções globais antes do comando.",
        allow_abbrev=False,
    )
    parser.add_argument("--root", metavar="PATH", default=".",
                        help="raiz do catálogo (padrão: diretório atual)")
    parser.add_argument("--json", action="store_true", help="emite o resultado como objeto JSON")
    commands = parser.add_subparsers(dest="command", required=True, metavar="COMANDO")

    def command(name, description):
        return commands.add_parser(name, help=description, description=description,
                                   allow_abbrev=False)

    listing = command("list", "Lista as entradas do catálogo.")
    listing.add_argument("category", nargs="?", choices=_CATEGORIES, metavar="CATEGORY",
                         help="categoria: roles, skills ou workflows (padrão: todas)")
    show = command("show", "Mostra a definição Markdown de uma entrada.")
    show.add_argument("category", choices=_CATEGORIES, metavar="CATEGORY",
                      help="categoria: roles, skills ou workflows")
    show.add_argument("id", metavar="ID", help="ID da entrada")
    role = command("resolve", "Resolve um papel, suas dependências e Skills associadas.")
    role.add_argument("id", metavar="ROLE_ID", help="ID do papel")
    command("validate", "Valida o manifesto e suas referências pelo Core.")
    command("version", "Informa as versões do software e do catálogo e a proveniência.")
    return parser


def _result(args):
    if args.command == "list" and args.category is not None:
        return list_components(args.root, args.category)
    if args.command == "show":
        return resolve(args.root, args.category, args.id, include_markdown=True)
    if args.command == "resolve":
        return resolve(args.root, "roles", args.id)
    if args.command == "validate":
        return validate_catalog(args.root)
    catalog = discover(args.root)
    if args.command == "version":
        return {
            "version": __version__,
            "schema_version": catalog["schema_version"],
            "provenance": catalog["provenance"],
        }
    return catalog


def _metadata(component, indent=""):
    lines = [f"{indent}{component['id']} — {component['definition']}"]
    for key, label in (
        ("requirements", "Requisitos"),
        ("restrictions", "Restrições"),
        ("depends_on", "Dependências diretas"),
        ("skills", "Skills associadas"),
    ):
        if values := component.get(key):
            lines.append(f"{indent}  {label}: {', '.join(values)}")
    return lines


def _human(command, result):
    if command == "show":
        return result["markdown"]
    if command == "validate":
        return f"Catálogo válido (schema_version: {result['schema_version']}).\n"
    if command == "version":
        provenance = result["provenance"]
        lines = [
            f"agents {result['version']}",
            f"schema_version: {result['schema_version']}",
            f"Proveniência: {provenance['state']}",
        ]
        if commit := provenance["commit"]:
            lines.append(f"HEAD observado: {commit}")
    elif command == "resolve":
        lines = _metadata(result["component"])
        for key, label in (("dependencies", "Dependências resolvidas"), ("skills", "Skills resolvidas")):
            if entries := result[key]:
                lines.append(f"{label}:")
                for entry in entries:
                    lines.extend(_metadata(entry, "  "))
    else:
        lines = []
        groups = (result["components"] if "category" not in result else
                  {result["category"]: result["components"]})
        for category, entries in groups.items():
            lines.append(f"{category}:")
            for entry in entries:
                lines.extend(_metadata(entry, "  "))
            if not entries:
                lines.append("  (sem entradas)")
    return "\n".join(lines) + "\n"


def main(argv=None, *, prog="agents"):
    # Evita tradução de quebras de linha (inclusive ao redirecionar no Windows).
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace", newline="\n")
    try:
        args = _parser(prog).parse_args(argv)
        result = _result(args)
        output = json.dumps(result, ensure_ascii=False) + "\n" if args.json else _human(args.command, result)
        sys.stdout.write(output)
        sys.stdout.flush()
    except ResolverError as exc:
        print(f"{prog}: {exc.code}: {exc}", file=sys.stderr)
        return 1
    except OSError:
        # Não repete a falha de escrita ao finalizar (por exemplo, pipe fechado).
        try:
            sys.stdout.close()
        except OSError:
            pass
        print(f"{prog}: falha de entrada/saída.", file=sys.stderr)
        return 1
    return 0
