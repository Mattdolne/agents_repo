"""Compare declared observations, without probing or authorizing the host."""

import json
from pathlib import Path


CONTRACT_VERSION = "1"
CAPABILITIES = {
    "read_definitions": "Recover definitions without executing them.",
    "query_catalog": "Query the structured catalog (Core, CLI or MCP).",
    "mcp_stdio": "Initialize, discover and call the local MCP server over stdio.",
    "skill_discovery": "Discover and load a Skill through the host.",
    "role_session": "Carry and use a selected role in a model-backed session.",
    "consumer_instructions": "Apply the consumer's own instruction hierarchy.",
    "separate_session": "Use a distinct session without the implementer's history or verdict.",
    "separate_checkout": "Use a physically separate checkout from the implementation checkout.",
    "pinned_revision": "Use independently confirmed immutable review inputs.",
    "supervised_dispatch": "Dispatch authorized roles and receive their identifiable results.",
}
STATES = ("demonstrated", "unavailable", "unknown")
RETRIEVAL_CAPABILITIES = {"read_definitions", "query_catalog", "mcp_stdio"}
REVIEW_CAPABILITIES = {"separate_session", "separate_checkout", "pinned_revision"}


def _document(document, fields):
    if not isinstance(document, dict) or document.keys() != fields:
        raise ValueError("Invalid contract fields.")
    if document["contract_version"] != CONTRACT_VERSION:
        raise ValueError("Unsupported contract version.")
    if not isinstance(document["id"], str) or not document["id"].strip():
        raise ValueError("Expected a non-empty document id.")


def _requirements(values):
    if not isinstance(values, list):
        raise ValueError("Expected a capability list.")
    result = set()
    for capability in values:
        if not isinstance(capability, str) or capability not in CAPABILITIES or capability in result:
            raise ValueError("Unknown or duplicate capability.")
        result.add(capability)
    return result


def evaluate(profile, scenario):
    """Return JSON-compatible capability gaps; never return an execution decision."""
    _document(profile, {"contract_version", "id", "synthetic", "capabilities"})
    _document(scenario, {"contract_version", "id", "purpose", "required", "optional"})
    if type(profile["synthetic"]) is not bool or not isinstance(profile["capabilities"], dict):
        raise ValueError("Invalid profile.")
    if scenario["purpose"] not in ("retrieval", "role_session", "independent_review", "orchestration"):
        raise ValueError("Unknown scenario purpose.")

    required = _requirements(scenario["required"])
    optional = _requirements(scenario["optional"])
    if not required or required & optional:
        raise ValueError("Required capabilities must be nonempty and disjoint from optional ones.")
    if scenario["purpose"] == "retrieval" and not required & RETRIEVAL_CAPABILITIES:
        raise ValueError("Retrieval requires at least one retrieval capability in required.")
    minimum = {
        "retrieval": set(),
        "role_session": {"role_session", "consumer_instructions"},
        "independent_review": REVIEW_CAPABILITIES | {"role_session", "consumer_instructions"},
        "orchestration": {"supervised_dispatch", "role_session", "consumer_instructions"},
    }[scenario["purpose"]]
    if not minimum <= required:
        raise ValueError("Scenario omits mandatory capabilities for its purpose.")

    states = {}
    for capability, observation in profile["capabilities"].items():
        if capability not in CAPABILITIES or not isinstance(observation, dict):
            raise ValueError("Unknown capability or invalid observation.")
        if not {"state"} <= observation.keys() or observation.keys() - {"state", "evidence"}:
            raise ValueError("Invalid observation fields.")
        state = observation["state"]
        evidence = observation.get("evidence", "")
        if (state not in STATES or not isinstance(evidence, str)
                or (state != "unknown" and not evidence.strip())):
            raise ValueError("Demonstrated and unavailable capabilities require evidence.")
        states[capability] = state

    def observations(capabilities):
        return {capability: states.get(capability, "unknown") for capability in sorted(capabilities)}

    mandatory = observations(required)
    extras = observations(optional)
    missing = {capability: state for capability, state in mandatory.items() if state != "demonstrated"}
    return {
        "contract_version": CONTRACT_VERSION,
        "profile": profile["id"],
        "scenario": scenario["id"],
        "synthetic": profile["synthetic"],
        "status": "incomplete" if missing else "synthetic_match" if profile["synthetic"] else "compatible",
        "required": mandatory,
        "missing_required": missing,
        "optional": extras,
        "authorization": "not_evaluated",
    }


def load_document(path):
    """Read one JSON document, rejecting duplicate keys instead of silently overriding."""
    def unique_keys(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError(f"Duplicate JSON key: {key}")
            result[key] = value
        return result

    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique_keys)
