# Stage and Atomically Replace Build Output

[简体中文](0006-stage-and-replace-build-output.md)

Status: accepted

Build the executable, **Release Archive**, and checksum files into a sibling **Build Staging Directory** next to `dist/`. Replace `dist/` as a whole only after building and offline verification succeed. Keep the old directory under a temporary renamed path during replacement; attempt to restore it on failure, and report the retained backup path if restoration fails.

## Trade-offs

- Writing directly into `dist/` uses less disk space, but a failure mixes the last working build with unverified files.
- Writing to a new output path each time preserves history, but CI and users lose a stable path and old packages could be uploaded by mistake.
- Sibling staging with directory renames briefly uses twice the disk space, yet preserves a stable entry point without mixing a prior archive into the current release. Two renames are not a single atomic transaction, so an interruption can be recovered from the retained previous directory.

## Data Protection

Since [ADR 0007](0007-single-user-data-directory-and-config-v2.en.md) removed portable `data/` mode, rebuilds no longer perform portable-data preservation checks and replace `dist/` as a whole. If you previously ran a legacy portable build or pointed `--data-dir` inside `dist/`, back up those files outside `dist/` first as described in the [development guide](../development.en.md#packaging).
