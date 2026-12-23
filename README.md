# Clash Config Doctor

Static checks for [Clash](https://github.com/Dreamacro/clash) / Mihomo YAML
configuration files. It catches the mistakes that most often break a
hand-edited config before the client even starts, and reports each one with a
line number.

No third-party dependencies: Python 3.10+ standard library only.

## What it checks

- Tab indentation (YAML forbids tabs for indentation)
- Duplicate proxy names
- Proxies missing `name`, `type`, `server`, or `port`
- Ports outside 1–65535, or non-numeric ports
- `proxy-groups` entries that reference proxies which do not exist
- Leftover placeholder values such as `YOUR_UUID_HERE`
- A missing top-level `proxies:` or `proxy-groups:` section

## Usage

```bash
python -m clash_config_doctor.cli path/to/config.yaml
python -m clash_config_doctor.cli --json path/to/config.yaml
```

On macOS, find the config your client is using:

```bash
python -m clash_config_doctor.cli --find-macos-config
```

Exit code is `0` when no errors are found, `1` when the config has errors,
and `2` for usage problems (missing file, missing argument), so it can gate a
CI job or a pre-commit hook.

Example output:

```text
config.yaml: 2 proxies, 1 proxy-groups
[error] line 14: proxy-group references unknown proxy 'Osaka-01'
FAILED: 1 error(s)
```

## Development

```bash
python -m unittest discover -s tests -v
```

CI runs the test suite on macOS and Ubuntu with Python 3.10 and 3.12.
macOS is a first-class target: many Clash-family clients (ClashX, ClashMi)
run on macOS and Apple Silicon, and their config locations and file
permissions differ from Linux, so the macOS paths are tested explicitly.

## Roadmap

- Validate `rules:` entries against known rule types
- Check `proxy-providers` health-check URLs
- Optional full YAML parsing when PyYAML is available

## License

MIT. See [LICENSE](LICENSE).
