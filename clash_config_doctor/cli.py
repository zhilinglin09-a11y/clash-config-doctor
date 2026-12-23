"""Command line interface for Clash Config Doctor."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .checker import check_file

MACOS_CONFIG_CANDIDATES = (
    "~/Library/Application Support/ClashX/config.yaml",
    "~/Library/Application Support/ClashMi/config.yaml",
    "~/.config/clash/config.yaml",
    "~/.config/mihomo/config.yaml",
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="clash-config-doctor",
        description="Static checks for Clash / Mihomo YAML configuration files.",
    )
    parser.add_argument("config", nargs="?", help="path to a Clash YAML config")
    parser.add_argument("--json", action="store_true", help="print the report as JSON")
    parser.add_argument(
        "--find-macos-config",
        action="store_true",
        help="list well-known macOS config locations that exist on this machine",
    )
    parser.add_argument("--version", action="version", version=__version__)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.find_macos_config:
        found = [
            str(Path(candidate).expanduser())
            for candidate in MACOS_CONFIG_CANDIDATES
            if Path(candidate).expanduser().is_file()
        ]
        if args.json:
            print(json.dumps({"macos_configs": found}, indent=2))
        elif found:
            print("\n".join(found))
        else:
            print("No well-known macOS Clash config found.")
        return 0

    if not args.config:
        build_parser().print_usage(sys.stderr)
        print("error: give a config path or use --find-macos-config", file=sys.stderr)
        return 2

    path = Path(args.config)
    if not path.is_file():
        print(f"error: no such file: {path}", file=sys.stderr)
        return 2

    report = check_file(path)
    if args.json:
        print(json.dumps(report.to_dict(), indent=2, ensure_ascii=False))
    else:
        print(f"{report.path}: {len(report.proxy_names)} proxies, "
              f"{len(report.group_names)} proxy-groups")
        for finding in report.findings:
            print(finding.format())
        print("OK" if report.ok else f"FAILED: {len(report.errors)} error(s)")
    return 0 if report.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
