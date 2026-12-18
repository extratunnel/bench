# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 ExtraTunnel (Someet Shende, Shivansh Dwivedi)
"""ExtraTunnel Cloud detector in strict mode (policy setting detection: "strict"): the default detectors plus the fail-closed
word rule ported from the app engine (every word outside public English vocabulary is sealed in prose lines)."""
import os
from runners import extratunnel_cloud as _base

NAME = "ExtraTunnel Cloud, strict"
KIND = _base.KIND
VERSION = "cloud/src/detect (working tree, Dec 2026), detection strict, min confidence 0.6"
NOTES = "Cloud detectors plus the fail-closed word rule (public English vocabulary from en_US SCOWL). No ML model."
os.environ["ET_MODE"] = "strict"
setup, mask, install_mb = _base.setup, _base.mask, _base.install_mb
