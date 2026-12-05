# 升级与旧数据迁移

[English](upgrade.en.md) · [返回使用指南](../README.md)

自 v0.2.1 起，Scoop、Homebrew 和一键安装版统一将数据放在 `~/.wechat-channels-downloader/`；便携版仍使用解压目录下的 `data/`。升级不会自动迁移或删除旧数据。

## 同一数据布局下升级

安装版用原渠道升级，不用搬数据。便携版先退出程序，把新版解压到新文件夹，再将备份的 `data/` 复制到新版程序旁的空 `data/`。如果目标已经有文件，先备份目标，不要整目录覆盖。

## v0.2.0 或更早：先找到旧目录

| 原安装方式 | 旧数据位置 |
| --- | --- |
| Scoop（默认按用户安装） | `%USERPROFILE%\scoop\persist\wechat-channels-downloader\` 下的 `data/` 和 `downloads/` |
| Scoop（自定义或全局安装） | 相应 Scoop 根目录的 `persist/wechat-channels-downloader/` 下的 `data/` 和 `downloads/`。按你的 Scoop 配置确认根目录；没有 `$env:SCOOP` 也可能是正常的默认安装。 |
| Homebrew | `$(brew --prefix)/var/wechat-channels-downloader/` 下的 `data/` 和 `downloads/` |
| 一键脚本或手动解压 | 旧程序目录下的 `data/` 和 `downloads/`；如果以前修改过下载位置，查看旧配置或记下实际路径。 |

## 需要继续使用旧数据时

1. 升级前关掉程序，备份旧 `data/` 和 `downloads/`；新版已用过的话，也备份新数据目录。不要公开分享备份。
2. 只将仍需要的 `data/session.json` **复制**到新数据目录的 `session.json`。若新版已有同名文件，保留它；旧登录态失效就重新扫码。个性设置在新版中重新配置，不用整目录覆盖。
3. 将旧下载复制到新数据目录下的 `downloads/`，同名文件夹跳过或改名；也可保留旧下载目录，并在[配置](user-guide.md#修改下载目录)里指向它。
4. 确认新版能正常启动、旧文件仍能打开，再决定是否清理备份。
