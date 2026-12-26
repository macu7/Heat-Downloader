"""Release catalog fetching, merge, and on-disk cache."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from heat_downloader.artifacts import app_dir
from heat_downloader.models import Release, merge_releases
from heat_downloader.patreon import fetch_patreon_releases
from heat_downloader.steam import fetch_steam_releases
from heat_downloader.steamdb import fetch_steamdb_releases

CATALOG_CACHE_NAME = "heat_catalog.json"
CACHE_TTL_SECONDS = 6 * 60 * 60


def catalog_cache_path() -> Path:
    return app_dir() / CATALOG_CACHE_NAME


def _parse_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None


def _release_to_json(release: Release) -> dict:
    return {
        "version": release.version,
        "title": release.title,
        "date": release.date.isoformat() if release.date else None,
        "source": release.source,
        "kind": release.kind,
        "buildid": release.buildid,
    }


def _release_from_json(item: dict) -> Release | None:
    try:
        version = str(item["version"]).strip()
        if not version:
            return None
        return Release(
            version=version,
            title=str(item.get("title") or version),
            date=_parse_datetime(item.get("date")),
            source=str(item.get("source") or "cache"),
            kind=str(item.get("kind") or "Unknown"),
            buildid=item.get("buildid"),
        )
    except (KeyError, TypeError, ValueError):
        return None


def load_catalog_cache(
    path: Path | None = None,
    *,
    max_age_seconds: int | None = CACHE_TTL_SECONDS,
) -> list[Release] | None:
    cache_path = path or catalog_cache_path()
    if not cache_path.exists():
        return None
    try:
        payload = json.loads(cache_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None

    saved_at = _parse_datetime(payload.get("saved_at") if isinstance(payload, dict) else None)
    if max_age_seconds is not None:
        if saved_at is None:
            return None
        stamp = saved_at if saved_at.tzinfo else saved_at.replace(tzinfo=timezone.utc)
        age = (datetime.now(timezone.utc) - stamp.astimezone(timezone.utc)).total_seconds()
        if age > max_age_seconds:
            return None

    raw = payload.get("releases") if isinstance(payload, dict) else payload
    if not isinstance(raw, list):
        return None
    releases = [item for item in (_release_from_json(x) for x in raw if isinstance(x, dict)) if item]
    return releases or None


def save_catalog_cache(releases: list[Release], path: Path | None = None) -> Path:
    cache_path = path or catalog_cache_path()
    payload = {
        "saved_at": datetime.now(timezone.utc).isoformat(),
        "releases": [_release_to_json(item) for item in releases],
    }
    cache_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return cache_path


def fetch_steam_family_releases(*, include_steamdb: bool = True) -> tuple[list[Release], list[str]]:
    """Fetch Steam partner events, then SteamDB as a second public source."""
    groups: list[Release] = []
    warnings: list[str] = []
    if not include_steamdb:
        return groups, warnings

    try:
        groups.extend(fetch_steam_releases())
    except RuntimeError as exc:
        warnings.append(str(exc))

    try:
        groups.extend(fetch_steamdb_releases())
    except RuntimeError as exc:
        warnings.append(str(exc))

    return groups, warnings


def fetch_live_releases(
    *,
    include_steamdb: bool = True,
    patreon_releases: list[Release] | None = None,
) -> tuple[list[Release], list[str]]:
    groups: list[list[Release]] = []
    warnings: list[str] = []

    if patreon_releases is None:
        try:
            groups.append(list(fetch_patreon_releases()))
        except RuntimeError as exc:
            warnings.append(str(exc))
    else:
        groups.append(list(patreon_releases))

    steam_releases, steam_warnings = fetch_steam_family_releases(include_steamdb=include_steamdb)
    warnings.extend(steam_warnings)
    if steam_releases:
        groups.append(steam_releases)

    return merge_releases(*groups), warnings
