# 更新日志

[English](CHANGELOG.en.md)

## [Unreleased]

### 工程、许可与文档改进

- 根目录补齐体现 MIT + Commons Clause v1.0 约束的 `LICENSE`，统一第三方声明为双语 `THIRD-PARTY-NOTICES.md` / `THIRD-PARTY-NOTICES.en.md`。
- 将日常检查工作流统一命名为 `ci.yml`，补充 `concurrency` 防重跑；升级 `release.yml` 从双语 `CHANGELOG` 自动提取先中后英的发布说明。
- 将截图与海报重命名为英文 `kebab-case` 并改用相对路径；补齐 `.gitattributes`、带脱敏提醒的 Issue 模板及核心文档双语支持。

## v0.2.1 (2026-12-03)

### 破坏性变更

- **统一安装版数据目录**：自 `v0.2.1` 起，Scoop、Homebrew 与一键脚本安装版统一将数据保存在 `~/.wechat-channels-downloader/`，不再使用旧版 `persist/` 或 `var/` 目录。**升级步骤**：旧版用户请先备份原数据目录，再按 [升级与迁移指南](docs/upgrade.md) 迁移 `session.json` 与已下载文件。

### 新增与修复

- 新增 `wcd` 短命令别名，补充 Scoop、Homebrew 与一键安装脚本支持。
- 严格校验便携版 `data/` 目录，修复 Windows 打包版控制台重定向输出与 UTF-8 编码问题。

## v0.2.0 (2026-11-26)

- 升级为紫色扁平化双主题界面与个人标识，支持跟随系统明暗切换。
- 迁移 GitHub Actions macOS 构建至 `macos-15`，完善四平台构建与打包校验。

## v0.1.0 (2026-10-23)

- 首个公开发布版本：支持通过元宝扫码登录下载微信视频号视频与图文内容，并生成本地离线查看页面。
