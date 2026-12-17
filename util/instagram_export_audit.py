"""Read-only parser for an account owner's Instagram data export."""

import json
import os
import re
import zipfile
from datetime import datetime, timezone


CATEGORY_ARRAY_KEYS = {
    "posts": {"media", "posts"},
    "comments": {"comments", "postcomments"},
    "likes": {"likesmedialikes", "likedposts", "likes"},
    "followers": {"followers", "relationshipsfollowers"},
    "following": {"relationshipsfollowing", "following"},
    "shares": {"shares", "sharedposts", "postshares"},
}

CATEGORY_FILENAMES = {
    "followers": re.compile(r"^followers(?:_\d+)?\.json$"),
    "following": re.compile(r"^(?:relationships_)?following(?:_\d+)?\.json$"),
    "posts": re.compile(r"^posts(?:_\d+)?\.json$"),
}


def _category_for_path(path):
    filename = path.replace("\\", "/").rsplit("/", 1)[-1].lower()
    if "comment" in filename:
        return "comments"
    if "like" in filename:
        return "likes"
    if "share" in filename:
        return "shares"
    for category, pattern in CATEGORY_FILENAMES.items():
        if pattern.match(filename):
            return category
    return None


def _normalized_key(value):
    return re.sub(r"[^a-z]", "", value.lower())


def _records_for_category(payload, category):
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)]

    keys = CATEGORY_ARRAY_KEYS[category]
    found = []

    def visit(value):
        if isinstance(value, dict):
            for key, child in value.items():
                if _normalized_key(key) in keys and isinstance(child, list):
                    found.extend(item for item in child if isinstance(item, dict))
                else:
                    visit(child)
        elif isinstance(value, list):
            for child in value:
                visit(child)

    visit(payload)
    if found:
        return found

    if isinstance(payload, dict) and any(
        key in payload for key in ("title", "string_list_data", "string_map_data")
    ):
        return [payload]
    return []


def _read_json(read_bytes, path):
    try:
        return json.loads(read_bytes(path).decode("utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ValueError("Invalid Instagram export JSON in {}: {}".format(path, error))


def _export_json_paths(export_path):
    if os.path.isdir(export_path):
        for root, directories, filenames in os.walk(export_path):
            directories.sort()
            for filename in sorted(filenames):
                if filename.lower().endswith(".json"):
                    full_path = os.path.join(root, filename)
                    yield os.path.relpath(full_path, export_path), full_path
        return

    if zipfile.is_zipfile(export_path):
        with zipfile.ZipFile(export_path) as archive:
            for name in sorted(archive.namelist()):
                if not name.endswith("/") and name.lower().endswith(".json"):
                    yield name, name
        return

    raise ValueError("Provide an extracted Instagram export directory or a ZIP file.")


def _read_export_file(export_path, archive, path):
    if archive is not None:
        return archive.read(path)
    full_path = os.path.join(export_path, path)
    with open(full_path, "rb") as source:
        return source.read()


def _identity(record):
    title = record.get("title")
    if isinstance(title, str) and title.strip():
        return title.strip().casefold()

    for values in record.values():
        if isinstance(values, list):
            for item in values:
                if isinstance(item, dict):
                    value = item.get("value")
                    if isinstance(value, str) and value.strip():
                        return value.strip().casefold()
    return None


def build_audit(export_path):
    """Build an audit report without extracting or modifying the supplied export."""
    export_path = os.path.abspath(export_path)
    if not os.path.exists(export_path):
        raise FileNotFoundError("Instagram export not found: {}".format(export_path))

    categories = {
        name: {"status": "not_in_export", "source_files": [], "records": []}
        for name in CATEGORY_ARRAY_KEYS
    }

    archive = zipfile.ZipFile(export_path) if zipfile.is_zipfile(export_path) else None
    try:
        for relative_path, read_path in _export_json_paths(export_path):
            category = _category_for_path(relative_path)
            if category is None:
                continue
            payload = _read_json(
                lambda path: _read_export_file(export_path, archive, path), read_path
            )
            group = categories[category]
            group["source_files"].append(relative_path)
            group["records"].extend(
                {
                    "source_file": relative_path,
                    "data": record,
                }
                for record in _records_for_category(payload, category)
            )
    finally:
        if archive is not None:
            archive.close()

    for group in categories.values():
        group["status"] = (
            "available"
            if group["records"]
            else "present_no_records"
            if group["source_files"]
            else "not_in_export"
        )

    follower_names = set()
    for record in categories["followers"]["records"]:
        identity = _identity(record["data"])
        if identity:
            follower_names.add(identity)

    following_names = set()
    for record in categories["following"]["records"]:
        identity = _identity(record["data"])
        if identity:
            following_names.add(identity)
    overlap_available = bool(
        categories["followers"]["source_files"] and categories["following"]["source_files"]
    )

    return {
        "schema_version": 1,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source": "instagram_account_owner_export",
        "categories": categories,
        "relationships": {
            "mutual_followers_following": {
                "status": "available" if overlap_available else "not_in_export",
                "count": len(follower_names & following_names) if overlap_available else None,
                "usernames": sorted(follower_names & following_names)
                if overlap_available
                else [],
            }
        },
        "unavailable_data": {
            "profile_visitors": {
                "status": "unavailable",
                "reason": (
                    "Instagram does not provide a complete profile visitor history "
                    "in its account export."
                ),
            }
        },
    }
