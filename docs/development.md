# 开发与排查指南

[English](development.en.md) · [普通用户使用指南](../README.md) · [词汇表](../GLOSSARY.md)

本文面向源码使用者和维护者。关键取舍见 [架构决策](adr/)。

## 源码运行

使用 uv 和 Python 3.11，按锁文件恢复项目依赖：

```sh
uv sync --locked
uv run --locked playwright install chromium
uv run --locked python main.py
```

源码与打包版统一默认使用 `~/.wechat-channels-downloader/` 作为**数据目录**；如需隔离开发或测试数据，请使用 `--data-dir <路径>`（不提供同类环境变量，也不再识别程序旁的 `data/`）。CLI 支持 `-h`/`--help`、`-v`/`--version`、`--paths`、`--data-dir <路径>`、`--smoke-test`、`--terminal-smoke-test`；临时排错可通过 `WCD_LOG_LEVEL=debug` 提高本次日志级别。

项目使用 Playwright 管理的 Chromium，不使用系统 Chrome 或 ChromeDriver。Linux 缺少浏览器运行库时，可按 Playwright 的提示安装系统依赖；CI 使用 `uv run --locked playwright install --with-deps --no-shell chromium`。这一步可能需要系统权限，普通运行不会自动安装系统软件。

已有终端中运行免安装程序：Windows 为 `./wechat-channels-downloader.exe`，Linux/macOS 为 `./wechat-channels-downloader`。Linux 服务器需要带终端的 SSH 会话，例如 `ssh -t 主机 'cd 解压目录 && ./wechat-channels-downloader'`。

## 检查与人工验收

```sh
uv run --locked mypy
uv run --locked python -m unittest discover -s tests -v
uv run --locked python main.py --smoke-test
```

自动检查使用真实 Chromium、临时目录和模拟服务，不读取真实登录态。它覆盖 TUI 流程、配置 v1→v2 原地升级、单实例锁、只读查询、打包产物离线启动和安装升级。Linux/macOS 还测试真实 PTY 退出恢复；Windows 不运行该 POSIX 检查。可单独验证源码入口：

```sh
uv run --locked python scripts/check_terminal.py "$PWD/.venv/bin/python" "$PWD/main.py"
```

用户手动验收：在目标桌面系统双击启动，用自己的微信扫码登录，验证会话复用；用有权保存的真实视频与图文检查下载、离线页面及本地播放；按需检查剪贴板和终端显示。记录实际测过的系统，不把 CI 当成人工验收。

## 打包

```sh
uv run --locked python scripts/build.py
uv run --locked python scripts/check_install.py
```

在目标系统构建，不跨平台打包。脚本先在同级**构建暂存目录**完成程序构建、离线验证（含 `-v`/`--version`/`--paths`/`--smoke-test`）、平铺归档和 SHA-256 计算，再整体替换**构建产物目录** `dist/`。成功后只留下本次的程序目录、一个对应平台的**发布包**（不含 `data/`）与 `SHA256SUMS.txt`；失败保留上次结果。

**注意**：重新构建会清除旧 `dist/` 中的内容；如曾将 `--data-dir` 指向 `dist/` 内或运行过旧版便携产物，请先将需要保留的文件备份到 `dist/` 之外。`check_install.py` 校验发布包不含 `data/`，并用临时主目录测试离线首次安装、升级及 `--version`/`-v`/`--paths`。

包顶层只分发 `README.md` 和 `README.en.md` 两份使用文档，其他文档链接转向公开仓库。README 宣传图直接引用仓库的 `docs/images/` 原图，避免向发布包复制整套开发文档；离线查看 README 时宣传图可能无法加载，不影响程序使用。

macOS 构建保留 Chromium 应用目录、符号链接与原有签名；`.app` 只是终端启动器。Linux `.desktop` 使用绝对图标路径，正常启动时若程序旁存在普通非链接 `wechat-channels-downloader.desktop` 会尝试刷新图标（程序目录只读或失败不阻断启动；只读查询跳过刷新）；安装脚本安装时会移除 `.desktop`。

## 界面与图标

主界面采用紫色现代扁平化风格，包含浅色（画布 `#F7F6FC`，主色 `#6D28D9`）与深色（画布 `#14121E`，主色 `#8B5CF6`）两套**外观模式**；按钮与顶部**外观下拉**采用 1 行无框扁平控件，**品牌区**底部分隔线为 `▀` 半高紫色渐变细线，二维码区域保持黑白。

默认跟随运行机器的系统明暗，也可手动选择浅色或深色；仅改变应用界面，不修改全局终端配置。模式持久化在 `<数据目录>/config.json` 的 `ui.appearance` 字段中，无法识别系统偏好时回退浅色；SSH 不读取客户端电脑的系统主题。

图标资产存放在 `downloader/assets/`：

- `logo.png` / `logo-dark.png`（512×512 RGBA）：TUI 浅色与深色图标；Linux `.desktop` 共用浅色图标，宣传海报使用深色图标；
- `logo.ico`（16–256 多帧）与 `logo.icns`（1024×1024）：用于 Windows EXE 与 macOS `.app` 图标。

TUI 探测到 Sixel 或 kitty 图片能力及像素格尺寸后绘制对应明暗版本，按可见单元格处理裁剪与遮挡；**显示微信登录二维码且窗口高度不足 32 行时自动收起**以免挤占二维码空间；无法确认能力、`NO_COLOR`、复用器或过窄过矮窗口同样回退为纯文字**品牌区**。输入框使用终端原生细竖线光标，正常退出恢复默认形状与颜色。

### 宣传海报

[宣传海报](images/poster.png)为 1800×2400 的 3:4 静态 PNG，使用现有 Pillow、本地图标和两张使用截图绘制，不联网、不读取登录态：

```sh
uv run --locked python scripts/draw_poster.py
```

非 Windows 环境可传入中文字体：`uv run --locked python scripts/draw_poster.py --font /path/to/Chinese-font.ttf`。

## 数据与隐私

**数据目录**默认 `~/.wechat-channels-downloader/`，仅通过 `--data-dir <路径>` 覆盖（拒绝符号链接与 Windows 重解析点，失效即退出不回退）：

- `config.json`：版本化配置文件（`version: 2`，自动原地升级合法的旧版 `version: 1`，拒绝未知更高版本及重复/未知键），保存 `ui.appearance`、`download.dir` 与 `logging.level`。
- `session.json`：独立保存的**元宝登录态**；扫码结束后清除临时 `login-qr.png`。
- `app.lock`：操作系统级每目录单实例锁（进程退出或崩溃自动释放）。
- `logs/app.log`（及单份轮转备份 `app.log.prev`，1 MiB 运行期自动轮换）：仅挂在 `downloader` 专属 logger（`propagate=False`），严格过滤白名单事件字段，不写 `stdout`/`stderr`，不接入 `httpx`/`playwright`/root logger。
- `downloads/`：默认**下载目录**，可在 `config.json` 中通过 `download.dir` 自定义（相对路径基于当前**数据目录**解析）。

macOS / Linux 创建目录用 `0o700`、敏感文件用 `0o600` 并在正常启动时收紧过宽权限（不跟随链接、不递归修改 `downloads/`）；Windows 若 `--data-dir` 位于用户主目录之外则给出目录权限自查提醒。

登录态、二维码及归档原始 JSON 可能包含敏感信息或时效访问参数，不进入公共日志、Git 或发布包。报告问题时只提供脱敏错误及复现条件。

## CI 与发布

- [CI](https://github.com/muzijin701/wechat-channels-downloader/actions/workflows/ci.yml) 在固定 runner（`windows-2022`、`ubuntu-24.04`、`macos-15`、`macos-15-intel`）上执行类型检查、完整测试、打包和离线安装升级检查，所有第三方 Action 均锁定 40 位提交 SHA。
- [Release](https://github.com/muzijin701/wechat-channels-downloader/actions/workflows/release.yml) 由 `v*` 标签或手动触发。`guard` 校验标签、版本号与双语 `CHANGELOG` 提取，四平台构建验证并核对 `SHA256SUMS.txt` 后生成构建溯源证明并公开 [Release](https://github.com/muzijin701/wechat-channels-downloader/releases)。确认 Release 公开且附件可下载后，再同步 Scoop / Homebrew。

更新用户流程时同步两份 README；开发细节维护在本文件，领域术语维护在 `GLOSSARY.md`，关键架构取舍记录在 `docs/adr/`。稳定代理规则见 [AGENTS.md](../AGENTS.md)。
