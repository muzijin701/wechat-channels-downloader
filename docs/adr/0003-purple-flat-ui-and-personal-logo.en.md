# Purple Modern Flat UI and Dual-Theme Personal Logo

[简体中文](0003-purple-flat-ui-and-personal-logo.md)

Status: accepted

The main interface adopts a high-contrast purple modern flat dual-theme design (light canvas `#F7F6FC` with primary `#6D28D9`; dark canvas `#14121E` with primary `#8B5CF6`), 1-row borderless flat color-block buttons, a single-row flat **Appearance Dropdown**, and a `▀` half-height purple TrueColor gradient divider (keeping the QR code area black and white). The **Brand Area** checks in the tightly cropped personal purple tabby cat logo assets for both themes (`logo-light.png` / `logo-dark.png` plus light-theme `logo.png` / `logo.ico` / `logo.icns`), removes the hand-drawn green icon script `tools/draw_logo.py`, and raises the Sixel palette cap from 64 to 256 colors. In standard and medium/small windows, the icon scales dynamically to 3–7 rows based on height and collapses automatically only when displaying the WeChat login QR code in a window shorter than 32 rows so it never crowds the QR code.

## Considered Options

- **Keep the green palette, 3-row thin-border buttons, and Pillow-drawn icon**: Inconsistent with personal branding; bordered buttons consume too much vertical space and require maintaining a separate drawing script.
- **Unconditionally hide the icon when terminal height is under 32 rows**: Drops the brand logo on a standard `80×24` terminal even when not scanning a QR code.

## Consequences

- Platform icons (`.ico` / `.icns` / `logo.png`) and dual-theme TUI icons (`logo-light.png` / `logo-dark.png`) are distributed directly in the repository, so packaging and CI have no external asset path dependencies.

Follow-up cleanup: `logo-light.png` and `logo.png` were byte-identical, so `logo.png` now serves as both the light TUI icon and the Linux desktop icon; the dark PNG and platform icons remain unchanged.
- Terminals that support native images automatically fall back to a text-only **Brand Area** during QR login in short windows and restore the icon once login completes.
