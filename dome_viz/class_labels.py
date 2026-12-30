#!/usr/bin/env python3
# class_labels — finds dome_semantic's class profiles and keys them by label
# Author: Pito Salas and Claude Code
# Version: 2
# Created: 2026-12-03
# Updated: 2026-12-30
# Open Source Under MIT license
"""Where an object's readable name comes from: "can" to "soda can", "CN".

`default_profile_path` finds the installed file, and `profiles_by_label`
loads it keyed the way `/semantic/targets` names things.
"""

from pathlib import Path

from ament_index_python.packages import (
    PackageNotFoundError,
    get_package_share_directory,
)
from dome_semantic.tracker.class_profiles import build_label_map, load_class_profiles

# dome_semantic owns the class names and abbreviations, and the camera image
# reads them from the same file, so the viewer cannot drift from either.
PROFILE_PACKAGE = "dome_semantic"
PROFILE_RELATIVE = "config/class_profiles.yaml"


def default_profile_path() -> str:
    """The installed class profiles, or "" when that package is not here.

    Labels are optional: with no profiles a target still shows its raw label,
    which is `name_and_id`'s designed fallback.
    """
    try:
        share = get_package_share_directory(PROFILE_PACKAGE)
    except PackageNotFoundError:
        return ""
    path = Path(share) / PROFILE_RELATIVE
    return str(path) if path.is_file() else ""


def profiles_by_label(path: str) -> dict:
    """Class profiles keyed by the detector label the robot publishes.

    `load_class_profiles` keys them by `canonical_class` ("soda can"),
    while `/semantic/targets` carries the detector label ("can"), so the
    two are joined through each profile's `detector_labels`.
    """
    by_canonical = load_class_profiles(path)
    label_map = build_label_map(by_canonical)
    return {label: by_canonical[canonical] for label, canonical in label_map.items()}
