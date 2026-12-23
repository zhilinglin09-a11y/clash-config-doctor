"""Static checks for Clash / Mihomo configuration files.

The checker is deliberately dependency-free. It does not try to be a full
YAML parser; instead it looks for the mistakes that most often break a
hand-edited Clash config before the client even starts:

* tab indentation (YAML forbids tabs for indentation)
* duplicate proxy names
* proxies missing ``name`` / ``type`` / ``server`` / ``port``
* ports outside 1-65535
* proxy-groups that reference proxies which do not exist
* leftover placeholder values such as ``YOUR_UUID_HERE``
* a missing top-level ``proxies:`` or ``proxy-groups:`` section

Every finding is reported with a 1-based line number when one is known.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

PLACEHOLDER_RE = re.compile(
    r"(YOUR_[A-Z_]+|CHANGE_ME|REPLACE_ME|example\.com|00000000-0000-0000-0000-000000000000)",
    re.IGNORECASE,
)
PROXY_ITEM_RE = re.compile(r"^(\s*)-\s+name:\s*(.+?)\s*$")
FIELD_RE = re.compile(r"^(\s*)([A-Za-z0-9_-]+):\s*(.*?)\s*$")
GROUP_REF_RE = re.compile(r"^(\s*)-\s+(.+?)\s*$")

REQUIRED_PROXY_FIELDS = ("name", "type", "server", "port")


@dataclass
class Finding:
    level: str  # "error" or "warning"
    message: str
    line: int | None = None

    def format(self) -> str:
        where = f"line {self.line}: " if self.line else ""
        return f"[{self.level}] {where}{self.message}"


@dataclass
class Report:
    path: str
    proxy_names: list[str] = field(default_factory=list)
    group_names: list[str] = field(default_factory=list)
    findings: list[Finding] = field(default_factory=list)

    @property
    def errors(self) -> list[Finding]:
        return [f for f in self.findings if f.level == "error"]

    @property
    def warnings(self) -> list[Finding]:
        return [f for f in self.findings if f.level == "warning"]

    @property
    def ok(self) -> bool:
        return not self.errors

    def to_dict(self) -> dict:
        return {
            "path": self.path,
            "ok": self.ok,
            "proxies": self.proxy_names,
            "proxy_groups": self.group_names,
            "findings": [
                {"level": f.level, "line": f.line, "message": f.message}
                for f in self.findings
            ],
        }


def _clean(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        value = value[1:-1]
    return value.strip()


def check_text(text: str, path: str = "<memory>") -> Report:
    report = Report(path=path)
    lines = text.splitlines()

    section: str | None = None
    current_proxy: dict[str, tuple[str, int]] | None = None
    proxy_start_line = 0
    seen_proxy_names: dict[str, int] = {}
    group_refs: list[tuple[str, int]] = []
    in_group_proxies = False
    has_proxies_section = False
    has_groups_section = False

    def finish_proxy() -> None:
        nonlocal current_proxy
        if current_proxy is None:
            return
        for required in REQUIRED_PROXY_FIELDS:
            if required not in current_proxy or not current_proxy[required][0]:
                name = current_proxy.get("name", ("<unnamed>", proxy_start_line))[0]
                report.findings.append(
                    Finding(
                        "error",
                        f"proxy '{name}' is missing required field '{required}'",
                        proxy_start_line,
                    )
                )
        if "port" in current_proxy:
            raw_port, port_line = current_proxy["port"]
            try:
                port = int(raw_port)
                if not 1 <= port <= 65535:
                    report.findings.append(
                        Finding("error", f"port {port} is outside 1-65535", port_line)
                    )
            except ValueError:
                report.findings.append(
                    Finding("error", f"port '{raw_port}' is not a number", port_line)
                )
        current_proxy = None

    for index, raw in enumerate(lines, start=1):
        if "\t" in raw[: len(raw) - len(raw.lstrip())]:
            report.findings.append(
                Finding("error", "tab used for indentation; YAML requires spaces", index)
            )

        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue

        if PLACEHOLDER_RE.search(raw):
            report.findings.append(
                Finding("warning", "possible placeholder value left in config", index)
            )

        indent = len(raw) - len(raw.lstrip(" "))

        if indent == 0 and stripped.endswith(":"):
            finish_proxy()
            section = stripped[:-1]
            in_group_proxies = False
            if section == "proxies":
                has_proxies_section = True
            elif section == "proxy-groups":
                has_groups_section = True
            continue

        if section == "proxies":
            item = PROXY_ITEM_RE.match(raw)
            if item and indent <= 2:
                finish_proxy()
                name = _clean(item.group(2))
                proxy_start_line = index
                current_proxy = {"name": (name, index)}
                if name in seen_proxy_names:
                    report.findings.append(
                        Finding(
                            "error",
                            f"duplicate proxy name '{name}' "
                            f"(first defined on line {seen_proxy_names[name]})",
                            index,
                        )
                    )
                else:
                    seen_proxy_names[name] = index
                    report.proxy_names.append(name)
                continue
            field_match = FIELD_RE.match(raw)
            if field_match and current_proxy is not None:
                key = field_match.group(2)
                if key in REQUIRED_PROXY_FIELDS and key != "name":
                    current_proxy[key] = (_clean(field_match.group(3)), index)

        elif section == "proxy-groups":
            item = PROXY_ITEM_RE.match(raw)
            if item and indent <= 2:
                name = _clean(item.group(2))
                report.group_names.append(name)
                in_group_proxies = False
                continue
            if stripped == "proxies:":
                in_group_proxies = True
                continue
            if in_group_proxies:
                ref = GROUP_REF_RE.match(raw)
                if ref:
                    group_refs.append((_clean(ref.group(2)), index))

    finish_proxy()

    if not has_proxies_section:
        report.findings.append(Finding("error", "no top-level 'proxies:' section found"))
    if not has_groups_section:
        report.findings.append(
            Finding("warning", "no top-level 'proxy-groups:' section found")
        )
    if has_proxies_section and not report.proxy_names:
        report.findings.append(Finding("error", "'proxies:' section defines no proxies"))

    known = set(report.proxy_names) | set(report.group_names) | {"DIRECT", "REJECT"}
    for ref_name, ref_line in group_refs:
        if ref_name not in known:
            report.findings.append(
                Finding(
                    "error",
                    f"proxy-group references unknown proxy '{ref_name}'",
                    ref_line,
                )
            )

    return report


def check_file(path: str | Path) -> Report:
    file_path = Path(path)
    text = file_path.read_text(encoding="utf-8", errors="replace")
    return check_text(text, path=str(file_path))
