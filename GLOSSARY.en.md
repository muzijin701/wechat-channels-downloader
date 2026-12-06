# WeChat Channels Downloader Glossary

[简体中文](GLOSSARY.md)

This project downloads videos and image posts referenced by WeChat Channels share links using a local Yuanbao sign-in state.

## Language

**Yuanbao Sign-in State**:
The authenticated state confirming the user has signed in to Tencent Yuanbao and Yuanbao still recognizes the session.
_Avoid_: Yuanbao cookie (cookies are only one possible carrier of sign-in state)

**Channels Share Link**:
A WeChat-generated `https://weixin.qq.com/sph/...` link pointing to one WeChat Channels post.
_Avoid_: Mini Program link (too broad)

**Channels Post**:
A single published item on WeChat Channels referenced by a **Channels Share Link**, either a **Video Post** or an **Image Post**.
_Avoid_: WeChat Channels (ambiguous between an account and a single post)

**Post Archive**:
The local bundle of media files and metadata preserved for offline viewing of one **Channels Post**.

**Video Post**:
A **Channels Post** whose primary media is video.

**Image Post**:
A **Channels Post** composed of one or more images and optional text.

**Brand Area**:
The top section of the main screen displaying the logo, title, summary, and **Appearance Dropdown**.
_Avoid_: header, banner

**Appearance Mode**:
User choice of light/dark color scheme: system, light, or dark.
_Avoid_: theme, skin, palette

**Appearance Dropdown**:
The control on the right of the **Brand Area** for switching **Appearance Mode**.
_Avoid_: theme switcher, skin menu

**Program Directory**:
The read-only install or extraction folder holding executables, bundled browser runtime, and distribution notices (on macOS, the parent directory containing `.app`), separate from user config, sign-in state, and downloads.
_Avoid_: portable app dir, package dir, current working directory

**Data Directory**:
The single local root storing config, **Yuanbao Sign-in State**, logs, and the default **Download Directory**, determined by **Portable Mode** or **Installed Mode**.
_Avoid_: config dir, cache dir, state dir

**Portable Mode**:
Self-contained mode locked whenever a portable `data/` folder exists beside the **Program Directory** (default after unpacking a **Release Archive**). Startup fails rather than falling back to **Installed Mode** if `data/` is unwritable or invalid.
_Avoid_: green edition, single-folder mode

**Installed Mode**:
Separated mode used when package managers or install scripts remove bundled `data/` (or for normal source runs), placing the **Data Directory** at `~/.wechat-channels-downloader` so upgrades preserve user data.
_Avoid_: global mode, system mode

**Download Directory**:
Local root saving **Post Archives**; defaults under the **Data Directory** or can be customized in config.
_Avoid_: output dir, save path, runtime dir

**Release Archive**:
The packaged distribution for one version and platform, shared across manual portable downloads, Scoop, Homebrew, and install scripts.

**Build Staging Directory**:
Private sibling workspace holding unverified build outputs before promotion; never distributed directly.

**Build Output Directory**:
The latest verified local build output (`dist/`), containing the app, **Release Archive**, and checksums; distinct from the user's **Data Directory**.
