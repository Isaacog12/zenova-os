#!/usr/bin/env bash
# The installer is stock Calamares; check the files it needs are present and valid.
set -Eeuo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
python3 - <<'PY'
from pathlib import Path
import yaml
root = Path("config/includes.chroot")
cal = root / "etc/calamares"
for path in [*cal.rglob("*.conf"), cal / "branding/zenova/branding.desc"]:
    assert isinstance(yaml.safe_load(path.read_text()), dict), f"bad YAML: {path}"
brand = yaml.safe_load((cal / "branding/zenova/branding.desc").read_text())
for name in [*brand["images"].values(), *brand["slideshow"]]:
    assert (cal / "branding/zenova" / name).is_file(), f"missing branding file {name}"
steps = yaml.safe_load((cal / "settings.conf").read_text())["sequence"]
assert "partition" in steps[0]["show"] and "partition" in steps[1]["exec"]
assert (root / "usr/local/bin/zenova-install").stat().st_mode & 0o111
print("Installer checks passed.")
PY
