# 项目约定

用户使用见 [README.md](README.md)（另有英文版 `README.en.md`）；领域术语见 [词汇表](GLOSSARY.md)，关键架构决策见 [docs/adr/](docs/adr/)，源码运行、打包、排查与平台验证边界见 [开发指南](docs/development.md)，版本历史见 [更新日志](CHANGELOG.md)。

- 使用 uv 和 Python 3.11，提交 `uv.lock`；同步依赖使用 `uv sync --locked`。
- 入口：`uv run --locked python main.py`。构建、安装验证与素材工具统一放在 `scripts/`，根目录保留用户安装脚本。打包：`uv run --locked python scripts/build.py`。
- 检查：`uv run --locked mypy`；完整测试：`uv run --locked python -m unittest discover -s tests -v`。先安装 Playwright 管理的 Chromium。自动化仅使用临时数据和模拟服务，见 [检查与人工验收](docs/development.md#检查与人工验收)。
- 构建通过后整体替换 `dist/`（不保留旧 `dist/` 中的用户数据，发布包不含 `data/`）。默认**数据目录**为 `~/.wechat-channels-downloader/`，仅支持 `--data-dir <路径>` 覆盖；不要用真实用户数据验证。
- 登录态、扫码图片和下载内容只保存在本地，不提交或上传；失败信息不得包含 Cookie、页面或带令牌的 URL。
- 项目 Markdown 文档遵循中英双语约定（`AGENTS.md`、`.github/` 除外），中文互链 `.md`、英文互链 `.en.md`。

## Agent skills

- **Issue tracker**：使用本仓库 GitHub Issues（`muzijin701/wechat-channels-downloader`）与 `gh` CLI；读写前先读 [Issue 规则](docs/agents/issue-tracker.md)。
- **Triage labels**：使用五个默认状态标签与 `bug` / `enhancement` 类别标签；详见 [标签规则](docs/agents/triage-labels.md)。
- **Domain docs**：单上下文布局，术语与决策维护见 [领域指南](docs/agents/domain.md)。
