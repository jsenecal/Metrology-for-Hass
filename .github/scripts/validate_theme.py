"""Validate themes/metro.yaml with the YAML loader Home Assistant uses."""

import logging
import re
import sys

from annotatedyaml.loader import load_yaml

COLORS = ("Red", "Blue", "Green", "Neon Green", "Orange", "Purple", "Slate")
STYLES = ("Metro", "Fluent")
STEPS = ("05", "10", "20", "30", "40", "50", "60", "70", "80", "90", "95")
MIN_TEXT_CONTRAST = 4.5
MIN_CONTROL_CONTRAST = 3
CONTROL_COLORS = ("state-active-color", "control-switch-on-color", "control-slider-color")
BACKGROUNDS = ("rgb-primary-background-color", "rgb-card-background-color")


def parse_color(value):
    """Return the RGB channels of a #rrggbb or rgb(r,g,b) color."""
    if match := re.fullmatch(r"#([0-9a-fA-F]{6})", value):
        return tuple(bytes.fromhex(match[1]))
    if match := re.fullmatch(r"rgb\((\d+), ?(\d+), ?(\d+)\)", value):
        return tuple(int(channel) for channel in match.groups())
    raise ValueError(f"unsupported color {value!r}")


def luminance(color):
    """Return the WCAG relative luminance of a color."""
    channels = [
        c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
        for c in (channel / 255 for channel in parse_color(color))
    ]
    return 0.2126 * channels[0] + 0.7152 * channels[1] + 0.0722 * channels[2]


def contrast(first, second):
    """Return the WCAG contrast ratio between two colors."""
    low, high = sorted((luminance(first), luminance(second)))
    return (high + 0.05) / (low + 0.05)


def walk(value, path):
    """Yield the path and text of every string in a theme."""
    if isinstance(value, dict):
        for key, child in value.items():
            yield from walk(child, f"{path} > {key}")
    elif isinstance(value, str):
        yield path, value


def check_theme(name, theme):
    """Yield the problems in one theme."""
    if theme.get("uix-theme") != name:
        yield f"{name}: uix-theme is {theme.get('uix-theme')!r}"

    modes = theme.get("modes") or {}
    if set(modes) != {"dark", "light"}:
        yield f"{name}: modes are {sorted(modes)}, expected dark and light"

    for step in STEPS:
        value = str(theme.get(f"ha-color-primary-{step}"))
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", value):
            yield f"{name}: ha-color-primary-{step} is {value}, expected #rrggbb"

    primary = str(theme.get("primary-color")).lower()
    for key in ("ha-color-primary-50", "graph-color-1"):
        if str(theme.get(key)).lower() != primary:
            yield f"{name}: {key} is {theme.get(key)}, expected {primary}"

    for path, text in walk(theme, name):
        if text.count("(") != text.count(")"):
            yield f"{path}: unbalanced parentheses"


def check_neon_contrast(name, theme):
    """Yield the unreadable color pairs in a Neon Green theme."""
    dark, light = theme["modes"]["dark"], theme["modes"]["light"]
    primary = theme["primary-color"]
    pairs = {
        "dark text on primary": (dark["accent-text-color"], primary),
        "light text on primary": (light["accent-text-color"], primary),
        "dark text on lit tiles": (
            dark["primary-text-color"],
            dark["metrology-tile-on-color"],
        ),
    }
    for label, colors in pairs.items():
        if (ratio := contrast(*colors)) < MIN_TEXT_CONTRAST:
            yield f"{name}: {label} contrast is {ratio:.2f}, need {MIN_TEXT_CONTRAST}"

    for mode, values in theme["modes"].items():
        for key in CONTROL_COLORS:
            for background in BACKGROUNDS:
                ratio = contrast(values[key], f"rgb({values[background]})")
                if ratio < MIN_CONTROL_CONTRAST:
                    yield (
                        f"{name}: {mode} {key} on {background} contrast is "
                        f"{ratio:.2f}, need {MIN_CONTROL_CONTRAST}"
                    )


def validate(path):
    """Return every problem in a theme file."""
    themes = load_yaml(path)
    expected = {f"{style} {color}" for style in STYLES for color in COLORS}
    errors = [f"missing theme: {name}" for name in sorted(expected - set(themes))]
    errors += [
        f"unexpected top-level key, would show in the theme picker: {name}"
        for name in sorted(set(themes) - expected)
    ]
    for name in sorted(expected & set(themes)):
        errors += check_theme(name, themes[name])
        if name.endswith("Neon Green"):
            try:
                errors += check_neon_contrast(name, themes[name])
            except (KeyError, ValueError) as err:
                errors.append(f"{name}: cannot check contrast: {err!r}")
    return errors


def main():
    """Validate the file named on the command line."""
    # Overriding a merged key is how the themes work, but the loader warns.
    logging.getLogger("annotatedyaml").setLevel(logging.ERROR)
    path = sys.argv[1] if len(sys.argv) > 1 else "themes/metro.yaml"
    errors = validate(path)
    for error in errors:
        print(f"::error file={path}::{error}")
    if not errors:
        print(f"{path}: all {len(STYLES) * len(COLORS)} themes are valid")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
