"""Download helpers."""

from __future__ import annotations

import shutil
from pathlib import Path
from urllib.parse import unquote

from tqdm import tqdm

from heat_downloader.http import BROWSER

MIN_FREE_MARGIN_BYTES = 64 * 1024 * 1024


def fmt_size(n: float) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} TB"


def _content_length(headers) -> int:
    try:
        return int(headers.get("Content-Length", 0) or 0)
    except (TypeError, ValueError):
        return 0


def download(url: str, dest_dir: str | Path, *, force: bool = False, log=None) -> Path | None:
    """Download a file with progress bar and resume support."""
    dest_dir = Path(dest_dir)
    filename = unquote(url.rsplit("/", 1)[-1])
    dest = dest_dir / filename
    partial = dest.with_suffix(dest.suffix + ".part")

    if dest.exists() and not force:
        if log:
            log.ok(f"already exists: {dest} ({fmt_size(dest.stat().st_size)})")
        return dest

    headers: dict[str, str] = {}
    initial_size = 0
    if partial.exists() and not force:
        initial_size = partial.stat().st_size
        headers["Range"] = f"bytes={initial_size}-"
        if log:
            log.info(f"resuming from {fmt_size(initial_size)}")
    elif partial.exists() and force:
        partial.unlink()

    total = 0
    accepts_range = False
    try:
        head = BROWSER.head(url, timeout=15, allow_redirects=True)
        if head.status_code == 200:
            total = _content_length(head.headers)
            accepts_range = head.headers.get("Accept-Ranges", "").lower() == "bytes"
    except Exception as exc:
        if log:
            log.warn(f"could not read file info first: {exc}")

    if initial_size and total and initial_size >= total:
        partial.replace(dest)
        if log:
            log.ok(f"saved: {dest} ({fmt_size(dest.stat().st_size)})")
        return dest

    if initial_size and not accepts_range:
        if log:
            log.warn("server doesn't support resume — restarting download")
        initial_size = 0
        headers.pop("Range", None)

    remaining = max(total - initial_size, 0) if total else 0
    if remaining:
        try:
            free = shutil.disk_usage(dest_dir).free
        except OSError:
            free = None
        if free is not None and free < remaining + MIN_FREE_MARGIN_BYTES:
            if log:
                log.err(
                    "not enough free disk space: "
                    f"need {fmt_size(remaining + MIN_FREE_MARGIN_BYTES)}, "
                    f"have {fmt_size(free)}"
                )
            return None

    try:
        response = BROWSER.get(url, stream=True, headers=headers, timeout=30)
        if initial_size and response.status_code == 200:
            if log:
                log.warn("server ignored resume request — restarting download")
            initial_size = 0
            headers.pop("Range", None)
            response.close()
            response = BROWSER.get(url, stream=True, timeout=30)
        response.raise_for_status()
        if not total:
            total = _content_length(response.headers) + initial_size
    except Exception as exc:
        if log:
            log.err(f"download failed: {exc}")
        return None

    mode = "ab" if initial_size else "wb"
    try:
        with open(partial, mode) as handle, tqdm(
            total=total or None,
            initial=initial_size,
            unit="B",
            unit_scale=True,
            desc=filename,
            ncols=80,
        ) as bar:
            for chunk in response.iter_content(65536):
                if not chunk:
                    continue
                handle.write(chunk)
                bar.update(len(chunk))
    except Exception as exc:
        if log:
            log.err(f"download interrupted: {exc}")
            log.info(f"partial file kept for resume: {partial}")
        return None
    finally:
        response.close()

    actual = partial.stat().st_size
    if total and actual != total:
        if log:
            log.err(
                f"incomplete download: got {fmt_size(actual)}, expected {fmt_size(total)}"
            )
            log.info(f"partial file kept for resume: {partial}")
        return None

    if dest.exists():
        dest.unlink()
    partial.replace(dest)
    if log:
        log.ok(f"saved: {dest} ({fmt_size(dest.stat().st_size)})")
    return dest
