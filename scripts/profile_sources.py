"""Validate the public assembly manifest and read only explicitly selected sources."""
from __future__ import annotations

import json
from pathlib import Path, PurePosixPath
import re
import tomllib

ROOT = Path(__file__).resolve().parents[1]


def relative_path(value: object) -> str:
    if (not isinstance(value, str) or not value or any(char in value for char in '\\:<>|?*')
            or any(ord(char) < 32 for char in value)
            or PurePosixPath(value).is_absolute()
            or any(part in {"", ".", ".."} or part.endswith((".", " ")) for part in value.split("/"))):
        raise ValueError(f"Unsafe manifest source path: {value!r}")
    return value


def source_path(root: Path, value: str) -> Path:
    name = relative_path(value)
    base = root.resolve()
    path = root.joinpath(*PurePosixPath(name).parts)
    for part in (path, *path.parents):
        if part.is_symlink() or (hasattr(part, "is_junction") and part.is_junction()):
            raise ValueError(f"Linked manifest source requires manual review: {part}")
        if part == root:
            break
    if not path.resolve().is_relative_to(base):
        raise ValueError(f"Manifest source escapes the repository: {value}")
    return path


def source_bytes(root: Path, value: str) -> bytes:
    path = source_path(root, value)
    if not path.is_file():
        raise ValueError(f"Manifest source is not a regular file: {value}")
    return path.read_bytes().replace(b"\r\n", b"\n")


def source_text(root: Path, value: str) -> str:
    return source_bytes(root, value).decode("utf-8").replace("\r", "\n")


def load(root: Path = ROOT) -> dict:
    data = json.loads(source_text(root, "manifest.json"))
    if (not isinstance(data, dict) or type(data.get("schema_version")) is not int
            or data["schema_version"] != 2
            or set(data) != {"schema_version", "markers", "profiles", "opencode_agents", "config"}):
        raise ValueError("Unknown assembly manifest schema")
    if PurePosixPath(relative_path(data["config"])).suffix != ".toml":
        raise ValueError("Shared config must be TOML")
    markers = data.get("markers")
    if (not isinstance(markers, dict) or set(markers) != {"begin", "end"}
            or any(not isinstance(value, str) or not value.strip() or "\n" in value or "\r" in value
                   for value in markers.values()) or markers["begin"] == markers["end"]):
        raise ValueError("Assembly manifest requires distinct single-line markers")
    profiles = data.get("profiles")
    if not isinstance(profiles, dict) or not profiles:
        raise ValueError("Assembly manifest requires profile recipes")

    for profile, docs in profiles.items():
        if not isinstance(profile, str) or not re.fullmatch(r"[a-z][a-z0-9_-]*", profile):
            raise ValueError("Invalid profile name in assembly manifest")
        if not isinstance(docs, dict) or not docs:
            raise ValueError("Profile requires instruction destinations")
        for name, parts in docs.items():
            relative_path(name)
            if "/" in name or PurePosixPath(name).suffix != ".md":
                raise ValueError(f"Unsafe instruction destination: {name}")
            if not isinstance(parts, list) or not parts:
                raise ValueError(f"Instruction destination requires ordered sources: {name}")
            for part in parts:
                if PurePosixPath(relative_path(part)).suffix != ".md":
                    raise ValueError(f"Unexpected instruction source: {part}")
            if len(parts) != len(set(parts)):
                raise ValueError("Duplicate instruction source")
    relative_path(data["opencode_agents"])
    return data


def documents(data: dict) -> tuple[str, ...]:
    return tuple(dict.fromkeys(name for docs in data["profiles"].values() for name in docs))


def config(root: Path, data: dict) -> dict:
    return tomllib.loads(source_text(root, data["config"]))


def instructions(root: Path, data: dict, profile: str) -> dict[str, str]:
    if profile not in data["profiles"]:
        raise ValueError(f"Unknown profile: {profile}")
    result = {}
    begin, end = data["markers"]["begin"], data["markers"]["end"]
    for name, paths in data["profiles"][profile].items():
        parts = [source_text(root, source).strip() for source in paths]
        if any(not part or begin in part or end in part for part in parts):
            raise ValueError("Instruction sources must be nonempty, unmarked fragments")
        result[name] = "\n\n".join((begin, *parts, end))
    return result
