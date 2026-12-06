# GitHub Actions 四平台自动化发布流水线

[English](0005-github-actions-release-pipeline.en.md)

Status: accepted

新增由 `v*` 标签及 `workflow_dispatch` 触发的 `.github/workflows/release.yml`（保留 CI 工作流负责日常 push/PR 验证并补齐 Windows 覆盖），采用三段式全自动发布流水线：前置 `guard` 校验标签格式、与 `pyproject.toml` 版本一致且目标标签尚未存在已公开 Release（严禁覆盖已公开版本）；原生构建矩阵覆盖 `windows-2022`、`ubuntu-24.04`、`macos-15`、`macos-15-intel`，执行类型检查、完整单测、离线打包与产物检查（Linux/macOS 含真实 PTY 退出恢复）；`publish` 作业汇总四平台产物、统一计算 `SHA256SUMS.txt`、通过 `actions/attest-build-provenance` 生成构建溯源证明，并直接自动发布公开 GitHub Release（由 GitHub 自动生成发布说明）。分发归档统一采用平铺目录结构与带版本号命名 `wechat-channels-downloader-<version>-<os>-<arch>.(zip|tar.gz)`（`windows`/`linux`/`macos` 与 `x86_64`/`arm64`），Release 仅附带各平台归档与 `SHA256SUMS.txt`，不重复上传 `install.ps1`/`install.sh`。

## Considered Options

- **仅在 CI 构建 Linux/macOS 测试包，Windows 本地打包并手工发布 Release**：已放弃；手工同步版本号、计算校验和与上传多平台资产易出错，且缺少构建溯源证明。
- **CI 仅创建 Draft 草稿 Release，人工确认后再点击公开**：拒绝；多出人工操作步骤且与 `wx-mini-video` 等兄弟项目公网校验链路冲突，改为把强校验前移至 `guard` 与四平台原生验证，通过后直接自动发布。
- **保持无版本号归档名（`wechat-channels-downloader-windows-x64.zip`）或保留顶层目录**：拒绝；带版本号及统一 `macos`/`x86_64` 命名可与同系项目保持一致、避免本地下载覆盖并便于排错溯源；平铺结构统一四个项目的压缩包布局。
- **维护 `CHANGELOG.md` 并在 `guard` 校验章节**：拒绝；四个项目统一不使用 `CHANGELOG.md`，直接由 GitHub 自动生成发布说明以减少维护负担。

## Consequences

- `publish` 作业为唯一申请 `contents: write`、`id-token: write` 与 `attestations: write` 权限的阶段，构建作业仅保留最小只读权限。
- `install.ps1` 与 `install.sh` 同步改为按平台后缀正则匹配带版本号归档、强制校验 `SHA256SUMS.txt`、移除随包空 `data/`，并补齐安装目录白名单标记与失败回滚；外部 Scoop 与 Homebrew 清单在正式发版后按 `SHA256SUMS.txt` 同步更新。
- 四个项目（`wechat-channels-downloader`、`matlab-shell`、`seu-lecture-reserve-http`、`wx-mini-video`）共用同一套标签驱动直接发布、平铺带版本号归档与前置 `guard` 规范。
