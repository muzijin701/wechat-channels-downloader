# 紫色现代扁平化界面与双主题个人标识

[English](0003-purple-flat-ui-and-personal-logo.en.md)

Status: accepted

主界面采用紫色高对比度现代扁平化双主题（浅色画布 `#F7F6FC`、主色 `#6D28D9`；深色画布 `#14121E`、主色 `#8B5CF6`）、1 行无框扁平色块按钮、单行扁平**外观下拉**与 `▀` 半高紫色真彩渐变分隔线（二维码区域保留黑白）。**品牌区**直接入库裁紧外围透明留白的双主题个人紫色狸花猫主标识（`logo-light.png` / `logo-dark.png` 与浅色系 `logo.png` / `logo.ico` / `logo.icns`），删除自绘绿色图标脚本 `tools/draw_logo.py`，并将 Sixel 编码调色板上限由 64 色升至 256 色；常规与中小窗口下图标按高度自适应 3–7 行显示，仅在显示微信登录二维码且窗口高度不足 32 行时自动收起以避免遮挤二维码。

## Considered Options

- **保留绿色系、3 行细线边框按钮与 Pillow 自绘图标**：与个人品牌视觉不统一，边框按钮占用过多垂直空间且需额外维护矢量脚本。
- **窗口低于 32 行时无条件隐藏图标**：`80×24` 常规终端在非扫码态下丢失品牌图标展示。

## Consequences

- 平台图标（`.ico` / `.icns` / `logo.png`）与双主题 TUI 图标（`logo-light.png` / `logo-dark.png`）随仓库直接分发，打包与 CI 不依赖外部资产路径。

后续整理：`logo-light.png` 与 `logo.png` 的字节相同，现由 `logo.png` 同时承担浅色 TUI 和 Linux 桌面图标；深色 PNG 和平台图标保留不变。
- 终端支持真图但处于矮窗扫码场景时自动回退为纯文字**品牌区**，扫码结束后恢复图标。
