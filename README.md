# Heat Downloader

[![Latest release](https://img.shields.io/github/v/release/macu7/Heat-Downloader?label=release)](https://github.com/macu7/Heat-Downloader/releases/latest)
[![Windows](https://img.shields.io/badge/platform-Windows-0078D4)](https://github.com/macu7/Heat-Downloader/releases/latest)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776AB)](https://www.python.org/)

**Heat Downloader** is a Windows command-line tool for finding and downloading **Anthro Heat** VR game release archives. It reads public Patreon posts, Steam partner events, and SteamDB patch notes, matches the archive on `anthroheat.net`, then downloads and optionally extracts it with 7-Zip.

Use it when you already have access to a build and want a faster way to probe the latest version, resume a large download, or keep a local archive history.

## Download

Get the current Windows build from [GitHub Releases](https://github.com/macu7/Heat-Downloader/releases/latest):

- `HeatDownloader-windows.zip` — recommended, includes `HeatDownloader.exe` and `heat_probes.json`
- `HeatDownloader.exe` — standalone executable
- `heat_probes.json` — probe cache

Or run from source with Python, as shown below.

- Source and issues: [github.com/macu7/Heat-Downloader](https://github.com/macu7/Heat-Downloader)
- Buy the game: [Anthro Heat on Steam](https://store.steampowered.com/app/2236060/Anthro_Heat/)

## Contents

- [Download](#download)
- [Features](#features)
- [Requirements](#requirements)
- [Quick start](#quick-start)
- [Command-line usage](#command-line-usage)
- [Version-name handling](#version-name-handling)
- [Probe cache](#probe-cache)
- [Antivirus false positives](#antivirus-false-positives)
- [Please support Anthro Heat](#please-support-anthro-heat)

## Features

- Finds the newest downloadable release without downloading it first.
- Lists recent Patreon, Steam, and SteamDB releases.
- Prints the release source, type, post date, archive URL, archive size, content type, and archive server modification time.
- Handles inconsistent version names between release posts and archive filenames, including Steam hotfix suffixes such as `1.2.0.2h2`.
- Caches the merged release catalog for a few hours so later menu actions stay fast.
- Resumes interrupted downloads when the server supports byte ranges, checks free disk space first, and verifies the finished file size.
- Optionally extracts archives with 7-Zip and shows extractor progress.
- Marks list entries that are already probed, downloaded, or extracted.

## Requirements

- Windows
- Python 3.10 or newer
- Internet access
- Optional: [7-Zip](https://www.7-zip.org/) for automatic extraction

Install Python dependencies from this folder:

```powershell
py -m pip install -r requirements.txt
```

## Quick start

Start the interactive menu:

```powershell
py .\heat_downloader.py
```

The interactive menu stays open until you quit (`q`). The main menu also shows the last downloaded version (from the recorded file, or the newest archive/folder in the output folder).

- `1` List recent releases (shows probe status and whether the build is already downloaded or extracted).
- `2` Probe latest archive, then ask whether to download/extract.
- `3` Probe a specific version, then ask whether to download/extract.
- `4` Advanced: output dir, catalog probe → JSON, saved probes, force re-download, paths.

## Command-line usage

List the newest releases:

```powershell
py .\heat_downloader.py --version
py .\heat_downloader.py list 15
```

Check the newest archive without downloading:

```powershell
py .\heat_downloader.py probe
```

Check only Patreon releases:

```powershell
py .\heat_downloader.py probe --patreon-only
```

Probe a specific version:

```powershell
py .\heat_downloader.py probe --version 1.6.2
```

Download the newest build to a folder:

```powershell
py .\heat_downloader.py download --output "D:\Games\HeatGame"
```

Download and extract a specific build:

```powershell
py .\heat_downloader.py download --version 1.7.0 --output "D:\Games\HeatGame" --extract
```

Use `--force` to download an archive again even when the final archive file is already present.

## Version-name handling

Release posts and archive filenames sometimes use different version spellings. For example, the July 18, 2026 Test post says `1.1.7.0`, while the real archive is named `Anthro Heat 1.7.0 Test.7z`.

The downloader now does the following:

1. Strips Steam hotfix suffixes such as `h` / `h2`, so `1.2.0.2h2` is treated as `1.2.0.2`.
2. Tries the exact source spelling first.
3. For a four-part version such as `a.b.c.d`, also tries `b.c.d`.
4. Looks at nearby release posts and adds fallback forms using their leading version component. For example, nearby `0.1.6.2` and `1.1.6.1` cause `1.6.2` to also be checked as `0.1.6.2` and `1.1.6.2`.
5. Prefers an exact match before any fallback match.

This keeps a genuine hotfix such as `1.6.2.1` intact while still allowing a badly prefixed release-post version to find its archive.

## Understanding dates

The probe prints two separate dates:

- **Release post date**: the date reported by Patreon or SteamDB.
- **Archive last modified**: the `Last-Modified` time reported by the archive server, shown in UTC.

The archive date can be checked before downloading.

For the current `1.7.0 Test` example, the archive server reports `2026-07-18 16:48:13 UTC`, matching the July 18 release post and the files in the extracted build.

## Probe cache

Successful probes are saved to `heat_probes.json` (next to the script/exe) and reused on later runs. Misses go into `not_found`. The file is kept compact (`version`/`url`/`kind`/`last_modified`/`size_bytes`) and is included in release zips.

```powershell
py .\heat_downloader.py probe-all --only-new
py .\heat_downloader.py probe-all --verify-old
py .\heat_downloader.py probe-all --verify-old --all
py .\heat_downloader.py probe-status
py .\heat_downloader.py probe-status --not-found
py .\heat_downloader.py probe-status --not-probed
```

`probe-all` shows a progress bar with ETA.


The [Release workflow](.github/workflows/release.yml) builds the Windows zip, uploads to VirusTotal when the secret is set, and attaches the files to the Release.

Release builds disable UPX and rebuild PyInstaller’s Windows bootloader from source to reduce antivirus false positives. You can reproduce a local build with `powershell -File .\build.ps1`.


## Antivirus false positives

Unsigned PyInstaller one-file EXEs are often flagged by heuristic/ML engines (for example Microsoft `Trojan:Win32/Wacatac.B!ml`, Elastic, Bkav, SecureAge) even when the program is clean. That is a tooling fingerprint issue, not evidence of malware in this repo.

If Windows Defender quarantines the release binary:

1. Prefer running from source: `py .\heat_downloader.py`
2. Or allow/restore the file after checking the public source and VirusTotal report linked on the GitHub Release
3. Report the EXE as a false positive to vendors (especially [Microsoft](https://www.microsoft.com/en-us/wdsi/filesubmission)) so definitions can be corrected

A code-signing certificate would improve reputation further; this project does not currently sign releases.


## Notes

- **Test** builds may be newer than a Milestone build, but may be less stable.
- `probe` does not download anything.
- Downloads are large; check the printed archive size before starting one.
- If extraction is skipped, install 7-Zip or extract the downloaded archive manually.
- You may need VPN to get access to patreon/anthroheat.net


## Please support Anthro Heat

Heat Downloader is an archive checker and loader for files you are authorized to access. It is not designed as a tool for piracy and should not replace buying the game.

If you enjoy Anthro Heat, please [buy it on Steam](https://store.steampowered.com/app/2236060/Anthro_Heat/) and, if you have a good time with it, consider leaving the developers a positive review. It is a small gesture that helps the team continue making and improving the game.