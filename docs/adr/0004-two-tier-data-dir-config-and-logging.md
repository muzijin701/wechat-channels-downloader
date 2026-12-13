# 两级数据目录、单一 `config.json` 与纯文件轮转日志

[English](0004-two-tier-data-dir-config-and-logging.en.md)

Status: superseded by [ADR 0007](0007-single-user-data-directory-and-config-v2.md)

将本地存储从单一程序旁布局重构为**程序目录**与**数据目录**分离模型，并统一跨项目两级选址规则：先通过 `lstat` 检查**程序目录**旁的 `data/`（非冻结源码运行仅在仓库根目录存在 `pyproject.toml` 且不在 `site-packages` 时检查），只要 `data/` 存在即锁定**便携模式**——仅在为可写普通目录且非符号链接/Windows junction 时启用，不可写或类型非法时直接报错退出，绝不静默回退；仅当 `data/` 不存在时进入**安装模式**，使用用户主目录下的 `~/.wechat-channels-downloader`（同样拒绝符号链接/junction 且不回退 OS 标准目录）。同步将**外观模式**（原 `appearance.json`）、**下载目录**自定义项（`download.dir`，为空默认 `<数据目录>/downloads`，相对路径以 `<数据目录>` 为基准）与日志级别收拢进零新增依赖的标准库版本化 `<数据目录>/config.json`（`version: 1`，严格拒绝重复键/未知键，损坏时报错不覆盖，TUI 切换外观时原子写回），**元宝登录态**继续独立存放在 `<数据目录>/session.json`；新增零新增依赖的标准库纯文件单备份轮转日志 `<数据目录>/logs/app.log`（超过 1 MiB 原子覆盖 `app.log.prev`，`0600` 权限，仅挂载 `downloader` 专属 logger 且 `propagate=False`，严禁写 `stdout`/`stderr` 与接入第三方 logger，仅记录白名单事件字段以守住隐私红线）。

## Considered Options

- **继续仅在程序旁保存便携数据（原 ADR 0001）**：已放弃；随包管理器（Scoop、Homebrew）与一键安装脚本引入，程序与用户数据混放导致升级边界不清、只读安装目录无法运行。
- **便携 `data/` 存在但不可写时静默回退到 `~/.wechat-channels-downloader`**：拒绝；容易让误将便携包解压至只读目录的用户以为**元宝登录态**与**动态归档**凭空丢失，改为存在即锁定**便携模式**并显式报错（fail-closed）。
- **便携模式将下载目录留在 `<程序目录>/downloads/`，仅安装模式放入 `<数据目录>/downloads/`**：拒绝；两模式目录结构不同构，增加打包校验、备份与文档心智负担，统一收拢至 `<数据目录>/downloads/` 并开放 `download.dir` 覆盖。
- **引入 `platformdirs`、`pydantic`、`tomlkit`、`loguru` 或 `structlog`**：拒绝；`platformdirs` 与统一 `~/.<app>` 策略方向相反；配置仅数个字段，引入 `pydantic`/`tomlkit` 增加 PyInstaller 包体积与启动开销；`loguru` 默认 `stderr` 与异常变量输出会破坏 Textual TUI 并威胁隐私边界。
- **为 v0.2.0 老安装渠道编写自动数据迁移**：拒绝；跨卷搬运与多渠道（`install.ps1`/`install.sh`/Scoop/Homebrew）历史软链冲突面大，采用干净切换并在发布说明给出手动搬迁指引。

## Consequences

- GitHub Releases 便携压缩包在根目录预置空 `data/` 目录以默认启用**便携模式**；一键安装脚本、Scoop 与 Homebrew 安装时移除空 `data/` 进入**安装模式**，升级可安全替换**程序目录**而不触碰用户数据（Windows 默认安装目录迁至 `%LOCALAPPDATA%\Programs\wechat-channels-downloader`）。
- **下载目录**校验从启动登录流程解耦，失效时仅阻断下载与 `Ctrl+O` 打开目录；Linux `.desktop` 图标刷新仅在**便携模式**执行；CLI 新增 `--version`/`--help`，不开放 `--data-dir`/`--config` 双轨覆盖，仅保留 `WCD_LOG_LEVEL` 临时排错覆盖。
- 屏蔽 `httpx` / `playwright` / root logger，防止 `httpx` 在 `INFO` 级别泄露带令牌的请求 URL；Windows 进入 TUI 前遇**数据目录**或配置错误，无父控制台时通过脱敏弹窗提示。
