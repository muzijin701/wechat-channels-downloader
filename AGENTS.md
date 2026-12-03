# 项目约定

用户使用见 [中文 README](README.md) / [English README](README.en.md)；领域术语见 [词汇表](GLOSSARY.md)，关键架构决策见 [docs/adr/](docs/adr/)，源码运行、打包、排查与平台验证边界见[开发指南](docs/development.md)。

- 使用 uv 和 Python 3.11，提交 uv.lock；同步依赖使用 `uv sync --locked`。
- 入口：`uv run --locked python main.py`。构建、安装验证与素材工具统一放在 `scripts/`，根目录保留用户安装脚本。打包：`uv run --locked python scripts/build.py`。
- 检查：`uv run --locked mypy`；完整测试：`uv run --locked python -m unittest discover -s tests -v`。先安装 Playwright 管理的 Chromium。自动化仅使用临时数据和模拟服务，见[检查与人工验收](docs/development.md#检查与人工验收)。
- 构建通过后才替换 `dist/`；发现旧产物含用户数据时拒绝覆盖，不自动搬迁。不要用真实用户数据验证。
- 登录态、扫码图片和下载内容只保存在本地，不提交或上传；失败信息不得包含 Cookie、页面或带令牌的 URL。

## Agent skills

### Issue tracker

读取或发布任务前，读 [Issue tracker](docs/agents/issue-tracker.md)，使用本仓库 GitHub Issues。

### Triage labels

分诊或修改标签前，读[标签映射](docs/agents/triage-labels.md)，使用五个默认角色。

### Domain docs

探索领域概念或设计变更前，读[领域文档](docs/agents/domain.md)，采用 single-context 布局。
