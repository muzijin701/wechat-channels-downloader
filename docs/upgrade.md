# 升级与旧数据迁移

[English](upgrade.en.md) · [返回首页](../README.md) · [配置与运行排查](user-guide.md)

自 `v0.3.0` 起，所有安装方式与免安装解压版统一将数据保存在 `~/.wechat-channels-downloader/`，取消旧版程序旁的 `data/` 便携模式。软件不会自动扫描、搬移或删除旧版目录。

## 原本已使用 `~/.wechat-channels-downloader/` 的用户

直接通过原渠道升级或解压新版即可，无需搬动数据目录。首次正常启动时，合法的旧版 `version: 1` `config.json` 会自动原地升级为 `version: 2`（不生成备份文件）。

## 曾使用旧版便携 `data/` 或 v0.2.0 及更早版本：先找到旧目录

| 原使用方式 | 旧数据位置 |
| --- | --- |
| v0.2.1 免安装便携版 | 旧程序目录下的 `data/`（内含 `config.json`、`session.json`、`downloads/`） |
| v0.2.0 或更早 Scoop（默认按用户安装） | `%USERPROFILE%\scoop\persist\wechat-channels-downloader\` 下的 `data/` 和 `downloads/` |
| v0.2.0 或更早 Scoop（自定义或全局安装） | 相应 Scoop 根目录的 `persist/wechat-channels-downloader/` 下的 `data/` 和 `downloads/` |
| v0.2.0 或更早 Homebrew | `$(brew --prefix)/var/wechat-channels-downloader/` 下的 `data/` 和 `downloads/` |
| v0.2.0 或更早一键脚本或手动解压 | 旧程序目录下的 `data/` 和 `downloads/`；如修改过下载位置，请查看旧配置 |

## 手动迁移步骤

1. 先退出程序，备份旧数据目录；如果 `~/.wechat-channels-downloader/` 中已有数据，也请单独备份。请勿公开分享备份。
2. 将需要沿用的文件**复制**到 `~/.wechat-channels-downloader/`：
   - `session.json`：保留登录态（若新目录已有有效登录态则无需覆盖；过期时重新扫码即可）。
   - `config.json`（v0.2.1 便携版）：复制后首次正常启动会自动原地升级为 `version: 2`；如原 `download.dir` 使用相对路径，请注意新版相对路径同样基于 `~/.wechat-channels-downloader/` 解析。
   - 已下载的动态归档：复制到 `~/.wechat-channels-downloader/downloads/`（同名目录跳过或改名），或保留原文件夹并在[配置](user-guide.md#修改下载目录)中用 `download.dir` 指向它的完整路径。
3. 运行新版（可先执行 `wcd --paths` 核对路径），确认正常启动且旧文件可打开后，再决定是否删除旧程序文件夹与备份。
