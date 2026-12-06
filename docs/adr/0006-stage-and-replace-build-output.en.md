# Stage and Atomically Replace Build Output

[简体中文](0006-stage-and-replace-build-output.md)

Status: accepted

Build the executable, **Release Archive**, and checksum files into a sibling **Build Staging Directory** next to `dist/`. Replace `dist/` as a whole only after building and offline verification succeed. Keep the old directory under a temporary renamed path during replacement; attempt to restore it on failure, and report the retained backup path if restoration fails.

## Trade-offs

- Writing directly into `dist/` uses less disk space, but a failure mixes the last working build with unverified files.
- Writing to a new output path each time preserves history, but CI and users lose a stable path and old packages could be uploaded by mistake.
- Sibling staging with directory renames briefly uses twice the disk space, yet preserves a stable entry point without mixing a prior archive into the current release. Two renames are not a single atomic transaction, so an interruption can be recovered from the retained previous directory.

## Data Protection

Check once before building and again before replacement. If the existing **Build Output Directory** contains user data or unsafe directory links, leave it untouched instead of moving anything automatically. Back it up outside the output directory manually as described in the [development guide](../development.en.md#packaging).
