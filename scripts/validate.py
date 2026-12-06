#!/usr/bin/env python3
"""Validate German Digital Twin Ecosystem datasets against schemas and integrity rules.

Works with pure Python 3 standard library (zero required external dependencies).
If ``jsonschema`` (Draft 2020-12) is installed, it is executed automatically in
addition to semantic and cross-dataset referential integrity checks. Use
``--stdlib-only`` to force the built-in structural JSON Schema validator.

Usage examples:
    python3 scripts/validate.py
    python3 scripts/validate.py --stdlib-only
    python3 scripts/validate.py --check-urls --url-report url-audit-report.md
    python3 scripts/validate.py --self-test
"""

from __future__ import annotations

import argparse
import concurrent.futures
import datetime
import json
import re
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

try:
    from jsonschema import Draft202012Validator  # type: ignore[import-not-found]
    HAS_JSONSCHEMA = True
except ImportError:
    Draft202012Validator = None
    HAS_JSONSCHEMA = False


REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DATA_DIR = REPO_ROOT / "data"
DEFAULT_SCHEMAS_DIR = REPO_ROOT / "schemas"

DATASETS: dict[str, tuple[str, str]] = {
    "citations": ("citations.json", "citations.schema.json"),
    "ecosystem": ("ecosystem.json", "ecosystem.schema.json"),
    "standards": ("standards.json", "standards.schema.json"),
    "submodels": ("submodels.json", "submodels.schema.json"),
    "toolkit": ("toolkit.json", "toolkit.schema.json"),
    "feedback": ("feedback.json", "feedback.schema.json"),
}

VALID_LAYERS = {
    "1-bedrock",
    "2-core-governance",
    "3-dataspace-infra",
    "4-ecosystem-apps",
    "cross-cutting",
}

DISTRICT_TO_LAYER: dict[str, str] = {
    "policy-strategy": "1-bedrock",
    "eu-regulation": "1-bedrock",
    "international-standards": "1-bedrock",
    "semantic-foundations": "1-bedrock",
    "core-hub": "2-core-governance",
    "industry-associations": "2-core-governance",
    "transport-bridge": "2-core-governance",
    "dataspace-building-blocks": "3-dataspace-infra",
    "manufacturing-x-dataspaces": "3-dataspace-infra",
    "sibling-dataspaces": "3-dataspace-infra",
    "academia-research": "4-ecosystem-apps",
    "ot-adopters": "4-ecosystem-apps",
    "it-enablers": "4-ecosystem-apps",
    "consultants-integrators": "4-ecosystem-apps",
    "testbeds-networks": "4-ecosystem-apps",
    "cross-cutting": "cross-cutting",
}

VALID_STAGES = {"create", "sdk", "host", "view", "validate", "exchange"}

ISO_DATE_RE = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")
USER_AGENT = (
    "GermanDigitalTwinEcosystem-Validator/2.0 "
    "(+https://github.com/german-digital-twin-ecosystem)"
)


class StdlibSchemaValidator:
    """Lightweight pure-stdlib JSON Schema Draft 2020-12 structural validator."""

    def __init__(self, root_schema: dict[str, Any]) -> None:
        self.root = root_schema
        self._regex_cache: dict[str, re.Pattern[str]] = {}

    def _compile(self, pattern: str) -> re.Pattern[str]:
        compiled = self._regex_cache.get(pattern)
        if compiled is None:
            compiled = re.compile(pattern)
            self._regex_cache[pattern] = compiled
        return compiled

    def _resolve_ref(self, ref: str) -> dict[str, Any]:
        if not ref.startswith("#/"):
            raise ValueError(f"Unsupported external $ref in stdlib validator: {ref}")
        node: Any = self.root
        for raw_part in ref[2:].split("/"):
            part = raw_part.replace("~1", "/").replace("~0", "~")
            if isinstance(node, dict) and part in node:
                node = node[part]
            else:
                raise ValueError(f"Unresolvable $ref pointer: {ref}")
        if not isinstance(node, dict):
            raise ValueError(f"$ref pointer did not resolve to schema object: {ref}")
        return node

    @staticmethod
    def _matches_type(value: Any, expected: str) -> bool:
        if expected == "null":
            return value is None
        if expected == "boolean":
            return isinstance(value, bool)
        if expected == "integer":
            return isinstance(value, int) and not isinstance(value, bool)
        if expected == "number":
            return isinstance(value, (int, float)) and not isinstance(value, bool)
        if expected == "string":
            return isinstance(value, str)
        if expected == "array":
            return isinstance(value, list)
        if expected == "object":
            return isinstance(value, dict)
        return True

    def iter_errors(self, instance: Any) -> list[str]:
        errors: list[str] = []
        self._validate(instance, self.root, "$", errors)
        return errors

    def _validate(
        self,
        instance: Any,
        schema: dict[str, Any],
        path: str,
        errors: list[str],
    ) -> None:
        if "$ref" in schema:
            target = self._resolve_ref(schema["$ref"])
            self._validate(instance, target, path, errors)

        if "oneOf" in schema:
            branch_matches = 0
            for sub in schema["oneOf"]:
                sub_errors: list[str] = []
                self._validate(instance, sub, path, sub_errors)
                if not sub_errors:
                    branch_matches += 1
            if branch_matches != 1:
                errors.append(
                    f"{path}: value must match exactly one schema in oneOf "
                    f"(matched {branch_matches})"
                )

        if "anyOf" in schema:
            matched = False
            for sub in schema["anyOf"]:
                sub_errors = []
                self._validate(instance, sub, path, sub_errors)
                if not sub_errors:
                    matched = True
                    break
            if not matched:
                errors.append(f"{path}: value did not match any schema in anyOf")

        if "allOf" in schema:
            for sub in schema["allOf"]:
                self._validate(instance, sub, path, errors)

        if "type" in schema:
            expected_types = (
                schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
            )
            if not any(self._matches_type(instance, t) for t in expected_types):
                actual = type(instance).__name__
                errors.append(
                    f"{path}: expected type {'|'.join(expected_types)}, got {actual}"
                )
                return

        if "enum" in schema and instance not in schema["enum"]:
            errors.append(
                f"{path}: {instance!r} is not one of {schema['enum']}"
            )

        if isinstance(instance, str):
            if "minLength" in schema and len(instance) < schema["minLength"]:
                errors.append(
                    f"{path}: string length {len(instance)} < minLength {schema['minLength']}"
                )
            if "maxLength" in schema and len(instance) > schema["maxLength"]:
                errors.append(
                    f"{path}: string length {len(instance)} > maxLength {schema['maxLength']}"
                )
            if "pattern" in schema and not self._compile(schema["pattern"]).search(instance):
                errors.append(
                    f"{path}: {instance!r} does not match pattern {schema['pattern']!r}"
                )

        if isinstance(instance, (int, float)) and not isinstance(instance, bool):
            if "minimum" in schema and instance < schema["minimum"]:
                errors.append(f"{path}: {instance} < minimum {schema['minimum']}")
            if "maximum" in schema and instance > schema["maximum"]:
                errors.append(f"{path}: {instance} > maximum {schema['maximum']}")

        if isinstance(instance, list):
            if "minItems" in schema and len(instance) < schema["minItems"]:
                errors.append(
                    f"{path}: array length {len(instance)} < minItems {schema['minItems']}"
                )
            if "maxItems" in schema and len(instance) > schema["maxItems"]:
                errors.append(
                    f"{path}: array length {len(instance)} > maxItems {schema['maxItems']}"
                )
            if schema.get("uniqueItems"):
                seen: set[str] = set()
                for idx, item in enumerate(instance):
                    canonical = json.dumps(item, sort_keys=True, ensure_ascii=False)
                    if canonical in seen:
                        errors.append(f"{path}[{idx}]: duplicate item {item!r}")
                    seen.add(canonical)
            if "items" in schema and isinstance(schema["items"], dict):
                item_schema = schema["items"]
                for idx, item in enumerate(instance):
                    self._validate(item, item_schema, f"{path}[{idx}]", errors)

        if isinstance(instance, dict):
            props = schema.get("properties", {})
            for req in schema.get("required", []):
                if req not in instance:
                    errors.append(f"{path}: missing required property {req!r}")
            additional = schema.get("additionalProperties", True)
            for key, val in instance.items():
                child_path = f"{path}.{key}"
                if key in props:
                    self._validate(val, props[key], child_path, errors)
                elif additional is False:
                    errors.append(f"{child_path}: unexpected additional property {key!r}")
                elif isinstance(additional, dict):
                    self._validate(val, additional, child_path, errors)


def validate_url_syntax(url: str) -> str | None:
    """Return an error reason if *url* is not a clean HTTP(S) URL, else None."""
    if not isinstance(url, str) or not url:
        return "empty URL"
    if any(ch.isspace() for ch in url):
        return "contains whitespace"
    if any(ch in url for ch in ('"', "<", ">", "`")):
        return "contains unsafe character"
    try:
        parsed = urllib.parse.urlparse(url)
    except ValueError as exc:
        return f"urlparse error: {exc}"
    if parsed.scheme not in ("http", "https"):
        return f"unsupported scheme {parsed.scheme!r} (expected http or https)"
    if not parsed.netloc:
        return "missing host/netloc"
    host = parsed.hostname
    if not host or "." not in host or host.startswith(".") or host.endswith("."):
        return f"invalid hostname {host!r}"
    try:
        _ = parsed.port
    except ValueError:
        return "invalid port"
    return None


def validate_calendar_date(value: Any, label: str, errors: list[str]) -> None:
    """Validate YYYY-MM-DD strings represent actual calendar dates."""
    if isinstance(value, str) and ISO_DATE_RE.match(value):
        try:
            datetime.date.fromisoformat(value)
        except ValueError as exc:
            errors.append(f"{label}: invalid calendar date {value!r} ({exc})")


def load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def check_schema_conformance(
    instance: Any,
    schema: dict[str, Any],
    filename: str,
    use_jsonschema: bool,
) -> list[str]:
    errors: list[str] = []
    if use_jsonschema and HAS_JSONSCHEMA and Draft202012Validator is not None:
        validator = Draft202012Validator(schema)
        for err in sorted(validator.iter_errors(instance), key=lambda e: list(e.path)):
            loc = "$"
            for part in err.path:
                loc += f"[{part}]" if isinstance(part, int) else f".{part}"
            errors.append(f"{filename} ({loc}): {err.message}")
    else:
        stdlib_validator = StdlibSchemaValidator(schema)
        for msg in stdlib_validator.iter_errors(instance):
            errors.append(f"{filename} ({msg})")
    return errors


def validate_datasets(
    data_dir: Path,
    schemas_dir: Path,
    stdlib_only: bool = False,
    strict_unused_citations: bool = False,
    require_verified: bool = False,
) -> tuple[list[str], list[str], dict[str, Any], dict[str, list[str]]]:
    """Validate all datasets. Returns (errors, warnings, summary, url_sources)."""
    errors: list[str] = []
    warnings: list[str] = []
    url_sources: dict[str, list[str]] = defaultdict(list)
    loaded: dict[str, dict[str, Any]] = {}
    schemas: dict[str, dict[str, Any]] = {}

    use_jsonschema = HAS_JSONSCHEMA and not stdlib_only

    for name, (data_file, schema_file) in DATASETS.items():
        schema_path = schemas_dir / schema_file
        if not schema_path.exists():
            errors.append(f"Missing schema file: {schema_path}")
            continue
        try:
            schemas[name] = load_json(schema_path)
        except json.JSONDecodeError as exc:
            errors.append(f"Invalid JSON in schema {schema_file}: {exc}")
            continue

        data_path = data_dir / data_file
        if not data_path.exists():
            errors.append(f"Missing data file: {data_path}")
            continue
        try:
            doc = load_json(data_path)
        except json.JSONDecodeError as exc:
            errors.append(f"Invalid JSON in {data_file}: {exc}")
            continue
        loaded[name] = doc
        errors.extend(check_schema_conformance(doc, schemas[name], data_file, use_jsonschema))

    # Stop early only if core dicts are missing or non-dict
    if any(not isinstance(loaded.get(k), dict) for k in DATASETS):
        return errors, warnings, {"loaded": sorted(loaded.keys())}, dict(url_sources)

    # Validate top-level dates
    for name, doc in loaded.items():
        validate_calendar_date(doc.get("last_updated"), f"{name}.json.last_updated", errors)

    def record_url(url: Any, location: str) -> None:
        if url is None:
            return
        if not isinstance(url, str):
            errors.append(f"{location}: URL must be string, got {type(url).__name__}")
            return
        reason = validate_url_syntax(url)
        if reason:
            errors.append(f"{location}: invalid URL {url!r} ({reason})")
        else:
            url_sources[url].append(location)

    # 1. Citations registry
    citations = loaded["citations"].get("citations", [])
    citation_keys: set[str] = set()
    unverified_keys: list[str] = []
    for idx, cit in enumerate(citations):
        if not isinstance(cit, dict):
            continue
        key = cit.get("key")
        loc = f"citations.json[{idx}] ({key})"
        if isinstance(key, str):
            if key in citation_keys:
                errors.append(f"{loc}: duplicate citation key {key!r}")
            citation_keys.add(key)
        validate_calendar_date(cit.get("date_accessed"), f"{loc}.date_accessed", errors)
        validate_calendar_date(cit.get("publication_date"), f"{loc}.publication_date", errors)
        record_url(cit.get("url"), f"{loc}.url")
        record_url(cit.get("archive_url"), f"{loc}.archive_url")
        if cit.get("verified") is False:
            unverified_keys.append(str(key))

    if unverified_keys:
        msg = (
            f"citations.json: {len(unverified_keys)} unverified citation(s): "
            + ", ".join(sorted(unverified_keys)[:15])
            + (" ..." if len(unverified_keys) > 15 else "")
        )
        if require_verified:
            errors.append(msg)
        else:
            warnings.append(msg)

    # 2. Unique ID collection across datasets
    def collect_unique_ids(items: list[Any], dataset_name: str) -> set[str]:
        ids: set[str] = set()
        for idx, item in enumerate(items):
            if not isinstance(item, dict):
                continue
            item_id = item.get("id")
            if isinstance(item_id, str):
                if item_id in ids:
                    errors.append(f"{dataset_name}.json[{idx}]: duplicate id {item_id!r}")
                ids.add(item_id)
        return ids

    entities = loaded["ecosystem"].get("entities", [])
    standards = loaded["standards"].get("standards", [])
    submodels = loaded["submodels"].get("submodels", [])
    tools = loaded["toolkit"].get("tools", [])
    feedback_items = loaded["feedback"].get("feedback_items", [])

    entity_ids = collect_unique_ids(entities, "ecosystem")
    standard_ids = collect_unique_ids(standards, "standards")
    submodel_ids = collect_unique_ids(submodels, "submodels")
    tool_ids = collect_unique_ids(tools, "toolkit")
    feedback_ids = collect_unique_ids(feedback_items, "feedback")

    all_record_ids = entity_ids | standard_ids | submodel_ids | tool_ids
    kind_to_ids = {
        "entity": entity_ids,
        "standard": standard_ids,
        "submodel": submodel_ids,
        "tool": tool_ids,
    }

    referenced_citations: set[str] = set()
    records_total = 0
    records_with_citations = 0

    def check_citation_refs(
        keys: Any,
        location: str,
        required_non_empty: bool = True,
    ) -> None:
        nonlocal records_total, records_with_citations
        if required_non_empty:
            records_total += 1
        if not isinstance(keys, list):
            if required_non_empty:
                errors.append(f"{location}: citation_keys must be a non-empty list")
            return
        if required_non_empty:
            if len(keys) == 0:
                errors.append(f"{location}: citation_keys cannot be empty (100% citation coverage required)")
            else:
                records_with_citations += 1
        for ck in keys:
            if isinstance(ck, str):
                if ck not in citation_keys:
                    errors.append(f"{location}: orphan citation_key {ck!r} not in data/citations.json")
                else:
                    referenced_citations.add(ck)

    def check_feedback_refs(refs: Any, location: str) -> None:
        if not isinstance(refs, list):
            return
        for fb_id in refs:
            if isinstance(fb_id, str) and fb_id not in feedback_ids:
                errors.append(f"{location}: unknown feedback_ref {fb_id!r} not in data/feedback.json")

    # Optional layer / district / stage metadata tables
    if isinstance(loaded["ecosystem"].get("layers"), list):
        seen_layers: set[str] = set()
        for idx, layer_meta in enumerate(loaded["ecosystem"]["layers"]):
            lid = layer_meta.get("id")
            if lid in seen_layers:
                errors.append(f"ecosystem.json.layers[{idx}]: duplicate layer id {lid!r}")
            seen_layers.add(str(lid))

    if isinstance(loaded["ecosystem"].get("districts"), list):
        seen_districts: set[str] = set()
        for idx, d_meta in enumerate(loaded["ecosystem"]["districts"]):
            did = d_meta.get("id")
            dlayer = d_meta.get("layer")
            if did in seen_districts:
                errors.append(f"ecosystem.json.districts[{idx}]: duplicate district id {did!r}")
            seen_districts.add(str(did))
            expected_layer = DISTRICT_TO_LAYER.get(str(did))
            if expected_layer and dlayer != expected_layer:
                errors.append(
                    f"ecosystem.json.districts[{idx}] ({did}): layer {dlayer!r} does not match "
                    f"canonical layer {expected_layer!r}"
                )

    if isinstance(loaded["toolkit"].get("stages"), list):
        seen_stages: set[str] = set()
        for idx, s_meta in enumerate(loaded["toolkit"]["stages"]):
            sid = s_meta.get("id")
            if sid in seen_stages:
                errors.append(f"toolkit.json.stages[{idx}]: duplicate stage id {sid!r}")
            seen_stages.add(str(sid))

    # 3. Validate ecosystem entities
    layer_counts: Counter[str] = Counter()
    district_counts: Counter[str] = Counter()
    relation_count = 0
    featured_entities = 0

    for idx, ent in enumerate(entities):
        if not isinstance(ent, dict):
            continue
        eid = ent.get("id", f"index-{idx}")
        loc = f"ecosystem.json ({eid})"
        layer = ent.get("layer")
        district = ent.get("district")

        if layer not in VALID_LAYERS:
            errors.append(f"{loc}: invalid layer {layer!r}")
        else:
            layer_counts[layer] += 1

        if district not in DISTRICT_TO_LAYER:
            errors.append(f"{loc}: invalid district {district!r}")
        else:
            district_counts[district] += 1
            expected_layer = DISTRICT_TO_LAYER[district]
            if layer in VALID_LAYERS and layer != expected_layer:
                errors.append(
                    f"{loc}: district {district!r} belongs to layer {expected_layer!r}, "
                    f"not {layer!r}"
                )

        sec_districts = ent.get("secondary_districts") or []
        if isinstance(sec_districts, list):
            for sd in sec_districts:
                if sd == district:
                    errors.append(
                        f"{loc}: secondary_districts duplicates primary district {district!r}"
                    )
                if sd not in DISTRICT_TO_LAYER:
                    errors.append(f"{loc}: invalid secondary_district {sd!r}")

        if ent.get("featured_in_poster") is True:
            featured_entities += 1

        record_url(ent.get("url"), f"{loc}.url")
        record_url(ent.get("repo_url"), f"{loc}.repo_url")
        check_citation_refs(ent.get("citation_keys"), loc, required_non_empty=True)
        check_feedback_refs(ent.get("feedback_refs"), loc)

        relations = ent.get("relations") or []
        if isinstance(relations, list):
            seen_edges: set[tuple[str, str, str]] = set()
            for r_idx, rel in enumerate(relations):
                if not isinstance(rel, dict):
                    continue
                relation_count += 1
                rloc = f"{loc}.relations[{r_idx}]"
                target_id = rel.get("target_id")
                target_kind = rel.get("target_kind", "entity")
                rel_type = rel.get("type", "")
                valid_pool = kind_to_ids.get(target_kind)
                if valid_pool is None:
                    errors.append(f"{rloc}: unknown target_kind {target_kind!r}")
                elif target_id not in valid_pool:
                    errors.append(
                        f"{rloc}: target_id {target_id!r} not found in {target_kind} dataset"
                    )
                if target_kind == "entity" and target_id == eid:
                    errors.append(f"{rloc}: self-referential relation on {eid!r}")
                edge_sig = (str(target_kind), str(target_id), str(rel_type))
                if edge_sig in seen_edges:
                    warnings.append(f"{rloc}: duplicate relation signature {edge_sig}")
                seen_edges.add(edge_sig)
                if "citation_keys" in rel:
                    check_citation_refs(rel.get("citation_keys"), rloc, required_non_empty=False)

    # 4. Validate standards
    for idx, std in enumerate(standards):
        if not isinstance(std, dict):
            continue
        sid = std.get("id", f"index-{idx}")
        loc = f"standards.json ({sid})"
        validate_calendar_date(std.get("publication_date"), f"{loc}.publication_date", errors)
        validate_calendar_date(std.get("effective_date"), f"{loc}.effective_date", errors)
        record_url(std.get("url"), f"{loc}.url")
        check_citation_refs(std.get("citation_keys"), loc, required_non_empty=True)
        check_feedback_refs(std.get("feedback_refs"), loc)

        issuing_eid = std.get("issuing_entity_id")
        if issuing_eid is not None and issuing_eid not in entity_ids:
            errors.append(f"{loc}: issuing_entity_id {issuing_eid!r} not in ecosystem.json")
        for rel_eid in std.get("related_entity_ids") or []:
            if rel_eid not in entity_ids:
                errors.append(f"{loc}: related_entity_id {rel_eid!r} not in ecosystem.json")
        for rel_sid in std.get("related_standard_ids") or []:
            if rel_sid == sid:
                errors.append(f"{loc}: related_standard_ids cannot reference itself ({sid!r})")
            elif rel_sid not in standard_ids:
                errors.append(f"{loc}: related_standard_id {rel_sid!r} not in standards.json")

    # 5. Validate submodels
    for idx, sm in enumerate(submodels):
        if not isinstance(sm, dict):
            continue
        smid = sm.get("id", f"index-{idx}")
        loc = f"submodels.json ({smid})"
        validate_calendar_date(sm.get("release_date"), f"{loc}.release_date", errors)
        record_url(sm.get("url"), f"{loc}.url")
        record_url(sm.get("repo_url"), f"{loc}.repo_url")
        check_citation_refs(sm.get("citation_keys"), loc, required_non_empty=True)
        check_feedback_refs(sm.get("feedback_refs"), loc)

        for rel_eid in sm.get("related_entity_ids") or []:
            if rel_eid not in entity_ids:
                errors.append(f"{loc}: related_entity_id {rel_eid!r} not in ecosystem.json")
        for rel_sid in sm.get("related_standard_ids") or []:
            if rel_sid not in standard_ids:
                errors.append(f"{loc}: related_standard_id {rel_sid!r} not in standards.json")

    # 6. Validate toolkit
    stage_counts: Counter[str] = Counter()
    for idx, tool in enumerate(tools):
        if not isinstance(tool, dict):
            continue
        tid = tool.get("id", f"index-{idx}")
        loc = f"toolkit.json ({tid})"
        stage = tool.get("stage")
        if stage not in VALID_STAGES:
            errors.append(f"{loc}: invalid stage {stage!r}")
        else:
            stage_counts[stage] += 1
        for sec_stage in tool.get("secondary_stages") or []:
            if sec_stage == stage:
                errors.append(f"{loc}: secondary_stages duplicates primary stage {stage!r}")
            if sec_stage not in VALID_STAGES:
                errors.append(f"{loc}: invalid secondary_stage {sec_stage!r}")

        maint_eid = tool.get("maintainer_entity_id")
        if maint_eid is not None and maint_eid not in entity_ids:
            errors.append(f"{loc}: maintainer_entity_id {maint_eid!r} not in ecosystem.json")
        record_url(tool.get("url"), f"{loc}.url")
        record_url(tool.get("repo_url"), f"{loc}.repo_url")
        check_citation_refs(tool.get("citation_keys"), loc, required_non_empty=True)
        check_feedback_refs(tool.get("feedback_refs"), loc)

    # 7. Validate feedback ledger
    record_url(loaded["feedback"].get("source_post_url"), "feedback.json.source_post_url")
    validate_calendar_date(
        loaded["feedback"].get("source_post_date"),
        "feedback.json.source_post_date",
        errors,
    )
    for idx, fb in enumerate(feedback_items):
        if not isinstance(fb, dict):
            continue
        fbid = fb.get("id", f"index-{idx}")
        loc = f"feedback.json ({fbid})"
        for aff_id in fb.get("affected_ids") or []:
            if aff_id not in all_record_ids:
                errors.append(
                    f"{loc}: affected_id {aff_id!r} not found in ecosystem, standards, "
                    "submodels, or toolkit"
                )
        if "citation_keys" in fb:
            check_citation_refs(fb.get("citation_keys"), loc, required_non_empty=False)

    # 8. Unused citations check
    unused = sorted(citation_keys - referenced_citations)
    if unused:
        msg = (
            f"citations.json: {len(unused)} unused citation key(s): "
            + ", ".join(unused[:15])
            + (" ..." if len(unused) > 15 else "")
        )
        if strict_unused_citations:
            errors.append(msg)
        else:
            warnings.append(msg)

    coverage_pct = (records_with_citations / records_total * 100.0) if records_total else 0.0
    summary = {
        "validator_engine": "jsonschema (Draft 2020-12)" if use_jsonschema else "stdlib",
        "entities": len(entities),
        "entities_featured_in_poster": featured_entities,
        "standards": len(standards),
        "submodels": len(submodels),
        "tools": len(tools),
        "citations": len(citations),
        "citations_verified": len(citations) - len(unverified_keys),
        "citations_referenced": len(referenced_citations),
        "citations_unused": len(unused),
        "feedback_items": len(feedback_items),
        "relations": relation_count,
        "unique_urls": len(url_sources),
        "citation_coverage_pct": round(coverage_pct, 2),
        "by_layer": dict(sorted(layer_counts.items())),
        "by_stage": dict(sorted(stage_counts.items())),
    }
    return errors, warnings, summary, dict(url_sources)


def _probe_single_url(url: str, timeout: float) -> dict[str, Any]:
    """Perform a polite HTTP HEAD (fallback GET on 400/403/405/406/501) reachability check."""
    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "text/html,application/xhtml+xml,application/json;q=0.9,*/*;q=0.8",
    }

    def attempt(method: str, extra_headers: dict[str, str] | None = None) -> tuple[int, str]:
        req_headers = dict(headers)
        if extra_headers:
            req_headers.update(extra_headers)
        req = urllib.request.Request(url, headers=req_headers, method=method)
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            status = getattr(resp, "status", resp.getcode())
            final_url = resp.geturl()
            if method == "GET":
                resp.read(512)
            return int(status), str(final_url)

    try:
        status, final_url = attempt("HEAD")
        return {
            "url": url,
            "final_url": final_url,
            "status": status,
            "method": "HEAD",
            "category": "OK" if 200 <= status < 400 else "BROKEN",
            "detail": f"HTTP {status}",
        }
    except urllib.error.HTTPError as head_err:
        if head_err.code in (400, 403, 405, 406, 501):
            try:
                status, final_url = attempt("GET", {"Range": "bytes=0-1023"})
                return {
                    "url": url,
                    "final_url": final_url,
                    "status": status,
                    "method": "GET",
                    "category": "OK" if 200 <= status < 400 else "BROKEN",
                    "detail": f"HTTP {status} (fallback GET)",
                }
            except urllib.error.HTTPError as get_err:
                code = int(get_err.code)
                cat = "WARN_RESTRICTED" if code in (401, 403, 429) else "BROKEN"
                return {
                    "url": url,
                    "final_url": url,
                    "status": code,
                    "method": "GET",
                    "category": cat,
                    "detail": f"HTTP {code}: {get_err.reason}",
                }
            except Exception as get_exc:  # noqa: BLE001
                return {
                    "url": url,
                    "final_url": url,
                    "status": None,
                    "method": "GET",
                    "category": "BROKEN",
                    "detail": f"{type(get_exc).__name__}: {get_exc}",
                }
        code = int(head_err.code)
        cat = "WARN_RESTRICTED" if code in (401, 403, 429) else "BROKEN"
        return {
            "url": url,
            "final_url": url,
            "status": code,
            "method": "HEAD",
            "category": cat,
            "detail": f"HTTP {code}: {head_err.reason}",
        }
    except Exception as exc:  # noqa: BLE001
        return {
            "url": url,
            "final_url": url,
            "status": None,
            "method": "HEAD",
            "category": "BROKEN",
            "detail": f"{type(exc).__name__}: {exc}",
        }


def audit_urls(
    url_sources: dict[str, list[str]],
    timeout: float = 12.0,
    workers: int = 8,
    report_path: Path | None = None,
) -> tuple[list[dict[str, Any]], int, int]:
    """Check HTTP reachability for all unique URLs concurrently."""
    urls = sorted(url_sources.keys())
    results: list[dict[str, Any]] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        future_map = {pool.submit(_probe_single_url, u, timeout): u for u in urls}
        for future in concurrent.futures.as_completed(future_map):
            res = future.result()
            res["locations"] = sorted(set(url_sources[res["url"]]))
            results.append(res)
    results.sort(key=lambda r: (r["category"], r["url"]))

    broken = sum(1 for r in results if r["category"] == "BROKEN")
    restricted = sum(1 for r in results if r["category"] == "WARN_RESTRICTED")

    if report_path is not None:
        report_path.parent.mkdir(parents=True, exist_ok=True)
        if report_path.suffix.lower() == ".json":
            report_path.write_text(
                json.dumps(results, indent=2, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
        else:
            lines = [
                "# URL Reachability Audit Report",
                "",
                f"- **Total unique URLs**: {len(results)}",
                f"- **OK**: {len(results) - broken - restricted}",
                f"- **Restricted (401/403/429 — verify manually)**: {restricted}",
                f"- **Broken (404/5xx/network error)**: {broken}",
                "",
                "| Category | Status | URL | Detail | Locations |",
                "| --- | --- | --- | --- | --- |",
            ]
            for r in results:
                status_str = str(r["status"]) if r["status"] is not None else "ERR"
                locs = ", ".join(r["locations"][:3])
                if len(r["locations"]) > 3:
                    locs += f" (+{len(r['locations']) - 3} more)"
                detail = str(r["detail"]).replace("|", "\\|")
                lines.append(f"| {r['category']} | {status_str} | {r['url']} | {detail} | {locs} |")
            report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    return results, broken, restricted


def _make_sample_fixture() -> dict[str, dict[str, Any]]:
    """Build a minimal valid fixture spanning all 6 datasets for self-testing."""
    return {
        "citations.json": {
            "schema_version": "2.0.0",
            "dataset_version": "2.0.0-test",
            "last_updated": "2026-01-15",
            "citations": [
                {
                    "key": "idta-overview-2025",
                    "type": "webpage",
                    "title": "Industrial Digital Twin Association Overview",
                    "authors_or_org": ["Industrial Digital Twin Association (IDTA)"],
                    "is_organizational_author": True,
                    "year": 2025,
                    "date_accessed": "2026-01-15",
                    "url": "https://industrialdigitaltwin.org/en/",
                    "source_tier": "standards-body",
                    "verified": True,
                },
                {
                    "key": "iec-63278-1-2023",
                    "type": "standard",
                    "title": "Asset Administration Shell for industrial applications - Part 1: Asset Administration Shell structure",
                    "authors_or_org": ["International Electrotechnical Commission (IEC)"],
                    "is_organizational_author": True,
                    "year": 2023,
                    "publication_date": "2023-12",
                    "date_accessed": "2026-01-15",
                    "standard_id": "IEC 63278-1:2023",
                    "publisher": "IEC",
                    "url": "https://webstore.iec.ch/publication/65628",
                    "source_tier": "standards-body",
                    "verified": True,
                },
                {
                    "key": "bader-aas-2020",
                    "type": "article",
                    "title": "The Asset Administration Shell: A Core Building Block for Digital Twins",
                    "authors_or_org": ["Bader, Sebastian", "Barnstedt, Erich"],
                    "is_organizational_author": False,
                    "year": 2020,
                    "container_title": "at - Automatisierungstechnik",
                    "volume": "68",
                    "issue": "5",
                    "pages": "300-310",
                    "doi": "10.1515/auto-2020-0001",
                    "date_accessed": "2026-01-15",
                    "url": "https://example.org/bader-2020",
                    "source_tier": "peer-reviewed",
                    "verified": True,
                },
            ],
        },
        "ecosystem.json": {
            "schema_version": "2.0.0",
            "dataset_version": "2.0.0-test",
            "last_updated": "2026-01-15",
            "entities": [
                {
                    "id": "iec",
                    "name": "International Electrotechnical Commission",
                    "short_name": "IEC",
                    "tagline": "International standards body publishing IEC 63278.",
                    "layer": "1-bedrock",
                    "district": "international-standards",
                    "v1_status": "retained",
                    "role_summary": "Develops international electrotechnical standards including the AAS series.",
                    "key_contributions": ["Publishes IEC 63278-1"],
                    "hq_location": "Geneva",
                    "country": "CH",
                    "founded_or_launched": 1906,
                    "aas_alignment": "core-standard",
                    "url": "https://www.iec.ch/",
                    "citation_keys": ["iec-63278-1-2023"],
                    "featured_in_poster": True,
                },
                {
                    "id": "idta",
                    "name": "Industrial Digital Twin Association",
                    "short_name": "IDTA",
                    "german_name": "Industrial Digital Twin Association e.V.",
                    "tagline": "User organization governing the Asset Administration Shell.",
                    "layer": "2-core-governance",
                    "district": "core-hub",
                    "secondary_districts": ["industry-associations"],
                    "v1_status": "retained",
                    "v1_note": "Central hub retained from v1 with updated AAS v3.1 details.",
                    "feedback_refs": ["FB-01"],
                    "role_summary": "Coordinates AAS specifications, submodel templates, and open-source tooling.",
                    "key_contributions": [
                        "Publishes AAS specifications",
                        "Curates IDTA 02xxx submodel templates",
                    ],
                    "hq_location": "Frankfurt am Main",
                    "country": "DE",
                    "founded_or_launched": "2020",
                    "aas_alignment": "core-standard",
                    "url": "https://industrialdigitaltwin.org/en/",
                    "repo_url": "https://github.com/admin-shell-io",
                    "citation_keys": ["idta-overview-2025", "bader-aas-2020"],
                    "relations": [
                        {
                            "target_id": "iec",
                            "type": "bridges_to",
                            "label": "Feeds AAS specs into IEC 63278",
                            "citation_keys": ["iec-63278-1-2023"],
                        }
                    ],
                    "featured_in_poster": True,
                },
            ],
        },
        "standards.json": {
            "schema_version": "2.0.0",
            "dataset_version": "2.0.0-test",
            "last_updated": "2026-01-15",
            "standards": [
                {
                    "id": "iec-63278-1",
                    "code": "IEC 63278-1:2023",
                    "title": "Asset Administration Shell structure",
                    "category": "international-standard",
                    "issuing_body": "IEC TC 65/WG 24",
                    "issuing_entity_id": "iec",
                    "layer": "1-bedrock",
                    "status": "published",
                    "publication_date": "2023-12",
                    "summary": "Core international standard for AAS structure.",
                    "aas_relevance": "Normative international foundation for AAS metamodel.",
                    "related_entity_ids": ["idta"],
                    "v1_status": "retained",
                    "url": "https://webstore.iec.ch/publication/65628",
                    "citation_keys": ["iec-63278-1-2023"],
                    "featured_in_poster": True,
                }
            ],
        },
        "submodels.json": {
            "schema_version": "2.0.0",
            "dataset_version": "2.0.0-test",
            "last_updated": "2026-01-15",
            "submodels": [
                {
                    "id": "idta-02006-digital-nameplate",
                    "idta_number": "IDTA 02006",
                    "name": "Digital Nameplate for industrial equipment",
                    "version": "3.0",
                    "status": "published",
                    "semantic_role": "Standardized electronic identification plate for industrial assets.",
                    "domain_group": "identification-documentation",
                    "lifecycle_phases": ["cross-lifecycle"],
                    "dpp_relevance": "core",
                    "related_standard_ids": ["iec-63278-1"],
                    "related_entity_ids": ["idta"],
                    "url": "https://industrialdigitaltwin.org/en/content-hub/submodels",
                    "citation_keys": ["idta-overview-2025"],
                    "featured_in_poster": True,
                }
            ],
        },
        "toolkit.json": {
            "schema_version": "2.0.0",
            "dataset_version": "2.0.0-test",
            "last_updated": "2026-01-15",
            "tools": [
                {
                    "id": "eclipse-basyx",
                    "name": "Eclipse BaSyx",
                    "stage": "host",
                    "secondary_stages": ["sdk", "view"],
                    "maintainer": "Eclipse Foundation / Fraunhofer IESE",
                    "license": "EPL-2.0",
                    "open_source": True,
                    "maturity": "production",
                    "languages": ["Java", "Python", "TypeScript"],
                    "summary": "Reference open-source AAS middleware platform.",
                    "aas_spec_support": "AAS v3.0",
                    "url": "https://eclipse.dev/basyx/",
                    "citation_keys": ["idta-overview-2025"],
                    "featured_in_poster": True,
                }
            ],
        },
        "feedback.json": {
            "schema_version": "2.0.0",
            "dataset_version": "2.0.0-test",
            "last_updated": "2026-01-15",
            "feedback_items": [
                {
                    "id": "FB-01",
                    "theme": "citations-provenance",
                    "source_comment_id": "C-01",
                    "summary": "Include primary citations for every entity and standard.",
                    "action_taken": "Added canonical citation registry and 100% coverage validation.",
                    "status": "addressed",
                    "affected_ids": ["idta", "iec-63278-1"],
                    "citation_keys": ["idta-overview-2025"],
                }
            ],
        },
    }


def run_self_test(schemas_dir: Path) -> int:
    """Validate schema files themselves and exercise positive/negative fixture pipelines."""
    print("Running self-test suite...")

    # 1. Check all 6 schema files are valid JSON & Draft 2020-12 meta-schemas
    for name, (_, schema_file) in DATASETS.items():
        path = schemas_dir / schema_file
        schema = load_json(path)
        if HAS_JSONSCHEMA and Draft202012Validator is not None:
            Draft202012Validator.check_schema(schema)
        print(f"  [OK] Schema valid: {schema_file}")

    with tempfile.TemporaryDirectory(prefix="gdte-selftest-") as tmp:
        tmp_path = Path(tmp)
        data_dir = tmp_path / "data"
        data_dir.mkdir()
        fixture = _make_sample_fixture()

        def write_fixture(fx: dict[str, dict[str, Any]]) -> None:
            for fname, payload in fx.items():
                (data_dir / fname).write_text(
                    json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8",
                )

        # 2. Valid fixture must pass BOTH stdlib and jsonschema modes
        write_fixture(fixture)
        modes = [True] + ([False] if HAS_JSONSCHEMA else [])
        for stdlib_only in modes:
            errs, warns, summary, _ = validate_datasets(
                data_dir, schemas_dir, stdlib_only=stdlib_only, strict_unused_citations=True
            )
            mode_label = "stdlib" if stdlib_only else "jsonschema"
            if errs or warns:
                print(f"  [FAIL] Valid fixture failed in {mode_label}: errs={errs} warns={warns}")
                return 1
            assert summary["citation_coverage_pct"] == 100.0
            print(f"  [OK] Valid fixture passed ({mode_label}, 100% citation coverage)")

        # 3. End-to-end generator scripts & determinism check
        scripts_dir = Path(__file__).resolve().parent
        cit_out = tmp_path / "citations"
        csv_out = tmp_path / "exports"
        viz_out = tmp_path / "viz" / "data-bundle.js"

        for script_name, extra_args in [
            ("generate_citations.py", ["--data-dir", str(data_dir), "--out-dir", str(cit_out)]),
            ("export_csv.py", ["--data-dir", str(data_dir), "--out-dir", str(csv_out)]),
            ("build_viz_data.py", ["--data-dir", str(data_dir), "--out", str(viz_out)]),
        ]:
            script_path = scripts_dir / script_name
            if not script_path.exists():
                print(f"  [FAIL] Missing generator script: {script_path}")
                return 1
            proc = subprocess.run(
                [sys.executable, str(script_path), *extra_args],
                capture_output=True,
                text=True,
                check=False,
            )
            if proc.returncode != 0:
                print(f"  [FAIL] {script_name} failed:\n{proc.stdout}\n{proc.stderr}")
                return 1
            print(f"  [OK] Executed {script_name}")

        # Verify expected outputs and determinism on second run
        expected_files = [
            cit_out / "references.bib",
            cit_out / "references.json",
            cit_out / "REFERENCES.md",
            csv_out / "entities.csv",
            csv_out / "standards.csv",
            csv_out / "submodels.csv",
            csv_out / "toolkit.csv",
            viz_out,
        ]
        snapshots = {}
        for ef in expected_files:
            if not ef.exists() or ef.stat().st_size == 0:
                print(f"  [FAIL] Missing or empty output: {ef}")
                return 1
            snapshots[ef] = ef.read_text(encoding="utf-8")

        # Validate CSL-JSON parses cleanly
        csl = json.loads(snapshots[cit_out / "references.json"])
        assert len(csl) == 3 and [c["id"] for c in csl] == [
            "bader-aas-2020",
            "idta-overview-2025",
            "iec-63278-1-2023",
        ]

        # Re-run to verify deterministic output
        subprocess.run(
            [sys.executable, str(scripts_dir / "generate_citations.py"), "--data-dir", str(data_dir), "--out-dir", str(cit_out)],
            check=True,
            capture_output=True,
        )
        subprocess.run(
            [sys.executable, str(scripts_dir / "build_viz_data.py"), "--data-dir", str(data_dir), "--out", str(viz_out)],
            check=True,
            capture_output=True,
        )
        for ef in [cit_out / "references.bib", cit_out / "references.json", cit_out / "REFERENCES.md", viz_out]:
            if ef.read_text(encoding="utf-8") != snapshots[ef]:
                print(f"  [FAIL] Non-deterministic output detected in {ef.name}")
                return 1
        print("  [OK] Deterministic outputs verified (BibTeX, CSL-JSON, REFERENCES.md, data-bundle.js)")

        # 4. Negative tests: confirm broken fixtures are caught in both modes
        negative_cases: list[tuple[str, Any]] = [
            (
                "orphan citation key",
                lambda f: f["ecosystem.json"]["entities"][0]["citation_keys"].append("nonexistent-key"),
            ),
            (
                "empty citation_keys",
                lambda f: f["standards.json"]["standards"][0].__setitem__("citation_keys", []),
            ),
            (
                "duplicate entity id",
                lambda f: f["ecosystem.json"]["entities"].append(
                    json.loads(json.dumps(f["ecosystem.json"]["entities"][0]))
                ),
            ),
            (
                "layer-district mismatch",
                lambda f: f["ecosystem.json"]["entities"][0].__setitem__("district", "core-hub"),
            ),
            (
                "invalid URL syntax",
                lambda f: f["toolkit.json"]["tools"][0].__setitem__("url", "ftp://bad host/path"),
            ),
            (
                "bad relation target",
                lambda f: f["ecosystem.json"]["entities"][1]["relations"][0].__setitem__("target_id", "ghost"),
            ),
            (
                "invalid calendar date",
                lambda f: f["citations.json"]["citations"][0].__setitem__("date_accessed", "2026-02-30"),
            ),
            (
                "unknown feedback_ref",
                lambda f: f["ecosystem.json"]["entities"][1].__setitem__("feedback_refs", ["FB-99"]),
            ),
            (
                "duplicate secondary_district",
                lambda f: f["ecosystem.json"]["entities"][1].__setitem__("secondary_districts", ["core-hub"]),
            ),
        ]

        for label, mutator in negative_cases:
            for stdlib_only in modes:
                broken = json.loads(json.dumps(fixture))
                mutator(broken)
                write_fixture(broken)
                errs, _, _, _ = validate_datasets(data_dir, schemas_dir, stdlib_only=stdlib_only)
                if not errs:
                    print(f"  [FAIL] Negative case not caught ({label}, stdlib_only={stdlib_only})")
                    return 1
            print(f"  [OK] Negative case rejected: {label}")

    print("All self-tests passed.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validate German Digital Twin Ecosystem JSON datasets."
    )
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    parser.add_argument("--schemas-dir", type=Path, default=DEFAULT_SCHEMAS_DIR)
    parser.add_argument(
        "--stdlib-only",
        action="store_true",
        help="Force pure-stdlib schema validation even when jsonschema is installed.",
    )
    parser.add_argument(
        "--check-urls",
        action="store_true",
        help="Audit HTTP/HTTPS reachability of all unique URLs across data/*.json.",
    )
    parser.add_argument("--timeout", type=float, default=12.0, help="Per-URL timeout in seconds.")
    parser.add_argument("--workers", type=int, default=8, help="Concurrent workers for --check-urls.")
    parser.add_argument(
        "--url-report",
        type=Path,
        default=None,
        help="Optional output path (.json or .md) for --check-urls results.",
    )
    parser.add_argument(
        "--strict-unused-citations",
        action="store_true",
        help="Fail if any citation in citations.json is not referenced by a dataset.",
    )
    parser.add_argument(
        "--require-verified",
        action="store_true",
        help="Fail if any citation has verified=false.",
    )
    parser.add_argument(
        "--allow-empty",
        action="store_true",
        help="Exit 0 with a notice if no data/*.json files exist yet.",
    )
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="Run built-in schema, validator, and generator self-tests in a temporary directory.",
    )
    args = parser.parse_args()

    if args.self_test:
        return run_self_test(args.schemas_dir)

    existing = [args.data_dir / df for df, _ in DATASETS.values() if (args.data_dir / df).exists()]
    if not existing and args.allow_empty:
        print(f"Notice: no data/*.json files found in {args.data_dir} (--allow-empty enabled).")
        return 0

    errors, warnings, summary, url_sources = validate_datasets(
        data_dir=args.data_dir,
        schemas_dir=args.schemas_dir,
        stdlib_only=args.stdlib_only,
        strict_unused_citations=args.strict_unused_citations,
        require_verified=args.require_verified,
    )

    print("=== German Digital Twin Ecosystem Validation Summary ===")
    for k, v in summary.items():
        print(f"  {k}: {v}")

    if warnings:
        print(f"\nWarnings ({len(warnings)}):")
        for w in warnings:
            print(f"  [WARN] {w}")

    if errors:
        print(f"\nErrors ({len(errors)}):")
        for e in errors:
            print(f"  [ERR]  {e}")
        return 1

    print("\nDataset validation PASSED (0 errors).")

    if args.check_urls:
        print(f"\nAuditing {len(url_sources)} unique URLs (timeout={args.timeout}s, workers={args.workers})...")
        results, broken, restricted = audit_urls(
            url_sources,
            timeout=args.timeout,
            workers=args.workers,
            report_path=args.url_report,
        )
        ok_count = len(results) - broken - restricted
        print(f"  OK: {ok_count} | Restricted (401/403/429): {restricted} | Broken: {broken}")
        for r in results:
            if r["category"] != "OK":
                print(f"  [{r['category']}] {r['url']} -> {r['detail']}")
        if args.url_report:
            print(f"  Report written to: {args.url_report}")
        if broken > 0:
            return 2

    return 0


if __name__ == "__main__":
    sys.exit(main())
