# 开发与排查指南

[普通用户使用指南](../README.md) · [English user guide](../README.en.md) · [词汇表](../GLOSSARY.md)

本文面向源码使用者和维护者。关键架构决策见 [Windows 单 Console EXE](adr/0002-windows-single-console-exe.md)、[紫色扁平界面与个人标识](adr/0003-purple-flat-ui-and-personal-logo.md)、[两级数据目录、单一 config.json 与纯文件轮转日志](adr/0004-two-tier-data-dir-config-and-logging.md) 与 [GitHub Actions 四平台自动化发布流水线](adr/0005-github-actions-release-pipeline.md)。

## 源码运行

使用 uv 和 Python 3.11，按锁文件恢复项目依赖：

```sh
uv sync --locked
uv run --locked playwright install chromium
uv run --locked python main.py
```

源码常规运行默认进入**安装模式**（使用 `~/.wechat-channels-downloader`）；若需在仓库根目录调试**便携模式**，可手动创建空 `data/` 目录（仅当根目录含 `pyproject.toml` 且非 `site-packages` 时识别）。CLI 支持 `--version`、`--help`、`--smoke-test`、`--terminal-smoke-test`；不提供 `--data-dir` / `--config` 覆盖，临时排错可通过 `WCD_LOG_LEVEL=debug` 提高本次日志级别。

项目使用 Playwright 管理的 Chromium，不使用系统 Chrome 或 ChromeDriver。Linux 缺少浏览器运行库时，可按 Playwright 的提示安装系统依赖；CI 使用 `uv run --locked playwright install --with-deps --no-shell chromium`。这一步可能需要系统权限，普通便携包运行不会自动安装系统软件。

已有终端中运行便携程序：Windows 为 `./wechat-channels-downloader.exe`，Linux/macOS 为 `./wechat-channels-downloader`。Linux 服务器需要带终端的 SSH 会话，例如 `ssh -t 主机 'cd 解压目录 && ./wechat-channels-downloader'`。

## 检查

```sh
uv run --locked mypy
uv run --locked python -m unittest discover -s tests -v
uv run --locked python main.py --smoke-test
```

测试从 TUI 用户流程运行真实 Chromium，只模拟元宝、微信及媒体等外部服务，并使用临时目录。`--smoke-test` 与 `--terminal-smoke-test` 使用隔离的临时**数据目录**，不读取本机真实登录态。

Linux/macOS 的完整测试还检查真实 PTY 的退出恢复。单独检查源码入口：

```sh
uv run --locked python tools/check_terminal.py "$PWD/.venv/bin/python" "$PWD/main.py"
```

该检查通过 `--terminal-smoke-test` 运行真实终端驱动、外观切换、输入和正常退出；macOS 只排除内核管理的 PENDIN 状态位。Windows 明确跳过 POSIX PTY 检查，需分别记录实际 Windows 控制台/Terminal 验证。

扫码、真实线上下载、视频解码、系统剪贴板、实际终端视觉和文件管理器双击需要目标环境单独验收。模拟流程、截图或较新系统的检查不能代替这些结果。

## 打包

```sh
uv run --locked python tools/build.py
```

构建必须在目标系统上运行，不能从 Windows 交叉生成 Linux/macOS 包。脚本校验 `pyproject.toml` 与 `downloader/__init__.py` 版本一致，生成 `dist/wechat-channels-downloader/`、平铺压缩包 `dist/wechat-channels-downloader-<version>-<os>-<arch>.(zip|tar.gz)` 与 `dist/SHA256SUMS.txt`，携带 Chromium、应用依赖、内部许可、安装标记 `.wechat-channels-downloader-install` 与空 `data/` 便携标记。

输出目录包含非空 `data/`、符号链接 `data` 或 `downloads/` 时会拒绝覆盖。先把旧程序与数据整体备份到其他位置；明确不再需要这些数据时再清理旧输出。构建后会从其他工作目录执行实际产物的 `--version`、`--help` 与 `--smoke-test` 检查，Windows 另检查单 EXE 的子系统、嵌入清单与特殊路径；Linux/macOS 另检查实际产物的 PTY 恢复；打包后校验归档仅包含空的 `data/` 标记目录且无顶层冗余目录。

包顶层只分发 `README.md` 和 `README.en.md` 两份使用文档，其他文档链接转向公开仓库。README 宣传图直接引用仓库的 `docs/images/` 原图，避免向便携包复制整套开发文档；离线查看 README 时宣传图可能无法加载，不影响程序使用。

macOS 构建保留 Chromium 应用目录、符号链接与原有签名；`.app` 只是终端启动器，**数据目录**位于 `.app` 外侧。Linux `.desktop` 使用绝对图标路径，仅在**便携模式**下首次运行及移动后刷新自身引用，安装脚本安装时会移除 `.desktop`。

## 界面与图标

主界面采用紫色现代扁平化风格，包含浅色（画布 `#F7F6FC`，主色 `#6D28D9`）与深色（画布 `#14121E`，主色 `#8B5CF6`）两套**外观模式**；按钮与顶部**外观下拉**采用 1 行无框扁平控件，**品牌区**底部分隔线为 `▀` 半高紫色渐变细线，二维码区域保持黑白。

默认跟随运行机器的系统明暗，也可手动选择浅色或深色；仅改变应用界面，不修改全局终端配置。模式持久化在 `<数据目录>/config.json` 的 `ui.appearance` 字段中，无法识别系统偏好时回退浅色；SSH 不读取客户端电脑的系统主题。

图标资产存放在 `downloader/assets/`，直接采用裁紧外围透明留白的个人紫色狸花猫圆角外框全身主标识：

- `logo-light.png` / `logo-dark.png`（512×512 RGBA）：TUI 随当前外观模式切换渲染；
- `logo.png`（512×512 RGBA）：供 Linux `.desktop` 启动器与宣传海报使用；
- `logo.ico`（16–256 多帧）与 `logo.icns`（1024×1024）：用于 Windows EXE 与 macOS `.app` 图标。

TUI 探测到 Sixel 或 kitty 图片能力及像素格尺寸后绘制对应明暗版本（Sixel 使用 256 色调色板与 Lanczos 重采样），按可见单元格处理裁剪与遮挡；常规与中小窗口下按高度自适应 3–7 行（`110×40` 占 7 行、`80×24` 占 5 行、`60×20` 占 3 行），**显示微信登录二维码且窗口高度不足 32 行时自动收起**以免挤占二维码空间；无法确认能力、`NO_COLOR`、复用器或过窄过矮窗口同样回退为纯文字**品牌区**。像素格尺寸在启动时测量，更改字号或 DPI 后应重启。

输入框使用终端原生细竖线光标；Windows 临时匹配光标颜色，正常退出恢复默认形状与颜色。字体由终端设置控制。

### 宣传海报

[宣传海报](images/宣传海报.png)为 1800×2400 的 3:4 静态 PNG，面向社交媒体。使用现有 Pillow、本地图标和两张使用截图绘制，不联网、不读取登录态：

```sh
uv run --locked python tools/draw_poster.py
```

脚本从自身位置查找素材，覆盖 `docs/images/宣传海报.png`，不改原始截图。默认使用 Windows 的微软雅黑常规和粗体；其他环境可显式传入已有中文字体（TTF、TTC 或 OTF）：

```sh
uv run --locked python tools/draw_poster.py --font /path/to/Chinese-font.ttf
```

指定字体时所有文字使用该字体，字形与排版可能变化；超出标题或地址边界时检查会失败。固定随机种子使相同素材、字体及 Pillow 版本的绘制可重复。脚本自检尺寸、主要文字边界、截图裁剪范围、二维码留白及输出像素。

二维码指向公开 GitHub 仓库，作为固定 PNG 数据嵌入脚本，重绘不需要 Node.js、二维码依赖或在线服务。修改仓库地址时须同时重新生成嵌入二维码，并重新核验载荷与手机扫码效果。

## 验证范围与平台边界

- **目标平台**：Windows 11 x64、Ubuntu 24.04 x64、macOS 14+（Intel 与 Apple Silicon）。单个平台通过不推断其他平台可用。
- **自动化检查边界**：`mypy`、`unittest`（含真实 Chromium 与 Textual TUI 流程）、`--smoke-test`、四平台 CI 打包与 POSIX PTY 退出检查仅使用临时目录与模拟外部服务，不读取真实登录态或连接真实微信/元宝接口。
- **人工验收边界**：真实微信扫码登录与复用、真实视频/图文下载、离线 HTML 媒体解码播放、文件管理器双击启动（含 Windows Terminal / `.app` / `.desktop`）、真彩色/Sixel/Kitty 终端实际观感均需在目标桌面环境单独验收。

## 运行问题排查

| 现象 | 排查方式 |
| --- | --- |
| Windows 报 DLL 加载失败 | 先确认已完整解压，路径不含分号 `;`，且 `_internal/` 未缺失 |
| 启动提示便携目录不可写或配置错误 | 检查程序旁 `data/` 权限（非符号链接/只读目录）或修复/删除损坏的 `config.json`；程序不会静默回退或覆盖损坏配置 |
| SSH 下浅色或渐变失真 | 检查真彩色声明，见下方 [SSH 颜色失真](#ssh-颜色失真) |
| 二维码不完整 | 放大终端窗口，按状态区提示操作 |
| 网络失败但此前已登录 | 优先重试，不删除旧登录态；明确过期时程序会重新扫码 |
| 想重新扫码或恢复默认配置 | 关闭程序后，删除数据目录中对应的 `session.json` 或 `config.json` |
| Linux/macOS 强制结束后输入不显示 | 在同一终端输入 `stty sane` 并回车；必要时用 `reset`，回车无效时尝试 Ctrl+J |
| 文件保存失败 | 检查**下载目录**是否可写、磁盘空间是否足够；程序不会静默改存其他位置 |
| HTML 不能播放某种视频 | 使用页面文件链接或本地播放器；不将文件存在等同于浏览器可解码 |

只保留最近一次结果；失败详情可展开。重复下载新建目录，部分失败或正常中断保留成功文件，强制杀进程或断电不保证最后记录完整。

### SSH 颜色失真

终端支持图片与支持真彩色是两项独立能力：Logo 显示正常，不代表界面颜色没有降级。本项目使用 Textual/Rich 自动检测颜色；在 Linux SSH 会话中，仅有 `TERM=xterm-256color` 且没有 `COLORTERM` 时，Rich 会将真彩色（如浅色 `#F7F6FC`、深色 `#14121E` 及半高紫色渐变线）量化为 256 色，导致浅色偏灰或渐变出现色块。

在运行程序的同一个 SSH 会话中检查：

```sh
printf 'TERM=%s\nCOLORTERM=%s\n' "$TERM" "$COLORTERM"
```

确认本地终端及中间链路支持真彩色后（例如 Windows Terminal 直接 SSH），先退出程序，再以真彩色变量启动：

```sh
COLORTERM=truecolor ./wechat-channels-downloader
```

源码入口同样可用 `COLORTERM=truecolor uv run --locked python main.py`。变量前缀只作用于本次启动，不修改服务器配置；不需要更换外观或重新下载。真正只支持 256 色的终端应保留自动降级，强制声明不会增加终端能力；经过 tmux/screen 时还需确认复用器配置及完整链路支持真彩色。

真彩色只影响颜色精度。“跟随系统”仍读取服务器的外观偏好，不读取 SSH 客户端的 Windows 主题。依据见 [Rich 颜色系统文档](https://rich.readthedocs.io/en/latest/console.html#color-systems)。

## 数据与隐私

**数据目录**按两级规则解析：**便携模式**（程序旁存在 `data/`，存在即锁定，不可写或非法链接直接报错不回退）或**安装模式**（`~/.wechat-channels-downloader`，不回退系统标准目录）。内部结构同构：

- `config.json`：唯一版本化配置文件（`version: 1`），保存 `ui.appearance`、`download.dir` 与 `logging.level`。
- `session.json`：独立保存的**元宝登录态**；扫码结束后清除临时 `login-qr.png`。
- `logs/app.log`（及单份轮转备份 `app.log.prev`，1 MiB 上限）：仅挂在 `downloader` 专属 logger（`propagate=False`），严格过滤白名单事件字段，不写 `stdout`/`stderr`，不接入 `httpx`/`playwright`/root logger。
- `downloads/`：默认**下载目录**，可在 `config.json` 中通过 `download.dir` 自定义（相对路径基于**数据目录**解析）。

登录态、二维码及归档原始 JSON 可能包含敏感信息或时效访问参数，不进入公共日志、Git 或发布包。报告问题时只提供脱敏错误及复现条件。

## CI 与发布

- [Verify and package](https://github.com/MuZiJin701/wechat-channels-downloader/actions/workflows/verify.yml) 在 Windows (`windows-2022`)、Ubuntu 24.04 x64、macOS 15 arm64、macOS 15 Intel 上执行类型检查、完整测试、构建及离线产物检查，并上传测试包 Artifacts。
- [Release](https://github.com/MuZiJin701/wechat-channels-downloader/actions/workflows/release.yml) 由 `v*` 标签（或 `workflow_dispatch`）触发：先在 `guard` 校验标签与 `pyproject.toml` / `downloader/__init__.py` 版本一致且禁止覆盖已公开 Release；再在四平台完成全量验证与打包；最后由 `publish` 汇总四平台平铺归档、统一生成 `SHA256SUMS.txt`、通过 `actions/attest-build-provenance` 生成构建溯源证明并自动发布 [Releases](https://github.com/MuZiJin701/wechat-channels-downloader/releases)。

更新用户流程时同步两份 README；开发细节维护在本文件，领域术语维护在 `GLOSSARY.md`，关键架构取舍记录在 `docs/adr/`。稳定代理规则见 [AGENTS.md](../AGENTS.md)。
