# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Metrology for Home Assistant is a collection of themes bringing Metro and Fluent design language (Microsoft Windows 10/11 style) to Home Assistant. It provides multiple color variants (Red, Blue, Green, Neon Green, Orange, Purple, Slate) with light and dark modes, plus custom Segoe UI typography.

This is a maintained fork of [Madelena/Metrology-for-Hass](https://github.com/Madelena/Metrology-for-Hass) tracking upstream 3.0. The fork adds the Neon Green variants; keep other differences from upstream small so merges stay easy.

**Minimum requirement:** Home Assistant 2026.6+, with UIX (not card-mod) for card, dialog and sidebar styling

## Architecture

**Single Theme File**: All theme definitions live in `/themes/metro.yaml`. This file uses YAML anchors extensively for DRY color definitions. Structure:
- Shared anchors, nested under a merged `modes` in Metro Red: `common-colors`, the dark/light, Metro and Fluent modes, and `common-uix-mods` (UIX CSS and templates)
- They are nested because HA lists every top-level key in the theme picker. Upstream keeps them as top-level `Common Base` entries, so merge upstream with `-Xignore-space-change` and keep new shared blocks nested
- 7 color variants, each a Metro (Win10) theme and a Fluent (Win11) theme that merges the Metro one

**Typography**: Font files in `/www/*.ttf` with `@font-face` definitions in `/www/style.css`

**No Build System**: This is a static configuration package. No dependencies, no build process.

## Validation

GitHub Actions run on pull requests and pushes to `main`:
- **Validate theme**: `.github/scripts/validate_theme.py` checks the theme list, modes, color ramps, parentheses and Neon Green contrast
- **HACS Action**: Checks the repository for Home Assistant Community Store compatibility

To validate locally: `pip install annotatedyaml && python .github/scripts/validate_theme.py`. Update `COLORS` in the script when adding a color.

Pushing a `v*` tag validates the theme and then creates a GitHub release. Tags containing `-` become prereleases.

## Key Files

- `/themes/metro.yaml` - Main theme file (edit this for theme changes)
- `/www/style.css` - Font face definitions
- `/hacs.json` - HACS community registration config

## Theme Structure Conventions

When editing `metro.yaml`:
- Define reusable colors as YAML anchors at the top (e.g., `primary-color: &primary-color "#ff0000"`)
- Reference anchors with `*anchor-name`
- Maintain consistency across all 14 theme variants (7 colors × 2 styles)
- Theme CSS variables follow Home Assistant and Material Design conventions
- Support for Mushroom cards and Browser Mod custom properties is included

**Color variants:**
- Each Metro theme includes a `ha-color-primary-*` ramp (05, 10, 20, 30, 40, 50, 60, 70, 80, 90, 95); Fluent inherits it
- The `-50` value and `graph-color-1` match the theme's `primary-color`
- Ramp steps follow `generateColorPalette` in the HA frontend (`src/common/color/palette.ts`)
- Each theme sets `uix-theme` to its own name
- Neon Green overrides text and active colors with dark green; `metrology-tile-on-color` sets the background of lit button tiles

## Code Style

- No trailing whitespace
- YAML indentation: 2 spaces
- Maintain existing anchor/reference patterns for color definitions
