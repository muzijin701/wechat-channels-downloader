# Windows Single Console EXE and Console Allocation Policy

[简体中文](0002-windows-single-console-exe.md)

Status: accepted

Windows distributes only a single Console-subsystem executable (`wechat-channels-downloader.exe`), embedding a `consoleAllocationPolicy=detached` manifest and handing off first to a standalone Windows Terminal (`pwsh.exe` → `powershell.exe` → `ComSpec`), falling back to `AllocConsole` and restoring the standard streams required by Python and Textual when Windows Terminal is missing or handoff fails. This keeps runs from an existing shell blocking in place until exit while preserving a clean double-click experience from the desktop GUI, treating Windows 11 24H2+'s flash-free launch as a compatible enhancement rather than a minimum OS requirement.

## Considered Options

- **Single GUI-subsystem EXE + `AttachConsole`**: Returns immediately to the prompt in CMD/PowerShell instead of blocking naturally until the TUI exits.
- **Dual EXEs (separate GUI launcher + CLI entry point)**: Adds distribution entry points and documentation complexity, breaking the simplicity of a single entry point.

## Consequences

- On earlier Windows 11 versions that ignore the `detached` manifest, double-clicking still allows an initial console window to flash briefly before handing off to Windows Terminal.
- Invalid standard streams (including `sys.__stdin__`/`sys.__stdout__`/`sys.__stderr__`) must be explicitly repaired before importing the TUI.
