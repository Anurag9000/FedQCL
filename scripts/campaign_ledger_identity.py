"""Preserve logical job IDs when rebuilding an unchanged campaign manifest."""

from __future__ import annotations

from pathlib import Path


def _canonical_repo_path(value):
    """Map an absolute path inside any FedQCL checkout to its repo-relative form."""
    if not isinstance(value, str) or not value.startswith("/"):
        return value
    parts = Path(value).parts
    for index, part in enumerate(parts):
        if part.startswith("FedQCL_Task"):
            return str(Path("<REPO>", *parts[index + 1:]))
    return value


def _canonical_paths(value):
    if isinstance(value, dict):
        return {key: _canonical_paths(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_canonical_paths(item) for item in value]
    if isinstance(value, str):
        return _canonical_repo_path(value)
    return value


def _replace_job_ids(value, semantic_by_id):
    """Canonicalize embedded logical IDs as their stable semantic identities."""
    if isinstance(value, dict):
        return {key: _replace_job_ids(item, semantic_by_id) for key, item in value.items()}
    if isinstance(value, list):
        return [_replace_job_ids(item, semantic_by_id) for item in value]
    if isinstance(value, tuple):
        return tuple(_replace_job_ids(item, semantic_by_id) for item in value)
    if isinstance(value, str):
        return semantic_by_id.get(value, value)
    return value


def _canonical_config(row, semantic_by_id):
    config = _canonical_paths(_replace_job_ids(row["config"], semantic_by_id))
    source = config.get("offline_source")
    if isinstance(source, str):
        path = Path(source)
        semantic_parent = semantic_by_id.get(path.parent.name, path.parent.name)
        config["offline_source"] = str(Path(semantic_parent) / path.name)
    return config


def _canonical_command(row):
    """Ignore checkout and interpreter paths but retain scientific arguments."""
    result = []
    for index, token in enumerate(row["command"]):
        name = Path(token).name if isinstance(token, str) else ""
        is_python = name == "python" or (
            name.startswith("python") and name[6:].replace(".", "").isdigit()
        )
        if index == 0 and isinstance(token, str) and token.startswith("/") and is_python:
            # The generator is run with the host's active Python. Its absolute
            # virtualenv/system path is deployment-specific, not part of the
            # experiment configuration (unlike the arguments after it).
            result.append("<PYTHON>")
            continue
        if not isinstance(token, str) or not token.startswith("/"):
            result.append(token)
            continue
        path = Path(token)
        parts = path.parts
        if "research_results" in parts:
            index = parts.index("research_results")
            result.append(str(Path("<RESULTS>", *parts[index + 2:])))
        elif "research_data" in parts:
            index = parts.index("research_data")
            result.append(str(Path("<DATA>", *parts[index + 1:])))
        else:
            result.append(_canonical_repo_path(token))
    return result


def preserve_logical_ids(jobs: list[dict], previous: list[dict]) -> list[dict]:
    """Reuse old IDs only when the complete semantic run set is unchanged."""
    if not previous:
        return jobs
    old_by_semantic = {row["semantic_id"]: row for row in previous}
    new_by_semantic = {row["semantic_id"]: row for row in jobs}
    if len(old_by_semantic) != len(previous) or len(new_by_semantic) != len(jobs):
        raise ValueError("campaign ledger contains duplicate semantic IDs")
    if len({row["id"] for row in previous}) != len(previous) or len({row["id"] for row in jobs}) != len(jobs):
        raise ValueError("campaign ledger contains duplicate logical IDs")
    old_ids = {row["id"] for row in previous}
    new_ids = {row["id"] for row in jobs}
    if any(dependency not in old_ids for row in previous for dependency in row["dependencies"]):
        raise ValueError("previous campaign ledger has a missing dependency")
    if any(dependency not in new_ids for row in jobs for dependency in row["dependencies"]):
        raise ValueError("rebuilt campaign ledger has a missing dependency")
    if set(old_by_semantic) != set(new_by_semantic):
        missing = sorted(set(old_by_semantic) - set(new_by_semantic))[:5]
        added = sorted(set(new_by_semantic) - set(old_by_semantic))[:5]
        raise ValueError(f"campaign run set changed; missing={missing}, added={added}")

    old_semantic_by_id = {row["id"]: row["semantic_id"] for row in previous}
    new_semantic_by_id = {row["id"]: row["semantic_id"] for row in jobs}
    id_map: dict[str, str] = {}
    for semantic_id, new in new_by_semantic.items():
        old = old_by_semantic[semantic_id]
        old_config = _canonical_config(old, old_semantic_by_id)
        new_config = _canonical_config(new, new_semantic_by_id)
        if (old["stage"] != new["stage"] or old["kind"] != new["kind"]
                or old_config != new_config or _canonical_command(old) != _canonical_command(new)):
            raise ValueError(f"scientific row changed for existing logical run {semantic_id}")
        old_deps = [old_semantic_by_id[key] for key in old["dependencies"]]
        new_deps = [new_semantic_by_id[key] for key in new["dependencies"]]
        if old_deps != new_deps:
            raise ValueError(f"dependency identities changed for existing logical run {semantic_id}")
        id_map[new["id"]] = old["id"]

    for row in jobs:
        row["dependencies"] = [id_map[key] for key in row["dependencies"]]
        row["config"] = _replace_job_ids(row["config"], id_map)
        row["id"] = id_map[row["id"]]
    if len({row["id"] for row in jobs}) != len(jobs):
        raise ValueError("logical run ID collision while reconciling campaign ledger")
    return jobs
