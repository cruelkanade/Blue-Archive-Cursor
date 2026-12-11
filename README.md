<p align="center">
  <a href="https://commons.wikimedia.org/wiki/File:Blue_Archive_EN_logo.svg">
    <img src="https://upload.wikimedia.org/wikipedia/commons/d/d0/Blue_Archive_EN_logo.svg" alt="Blue Archive" width="240">
  </a>
</p>
<h1 align="center">Kuro Cursor</h1>

<p align="center">自由搭配 · 动态光标 · 自定义尺寸 · 浏览器兼容</p>

![KuroCursor 主界面（原创测试素材）](docs/preview.png)

## 主要功能

- 22 种指针用途；支持混搭不同主题。
- 支持多选导入 Windows CUR、ANI、ICO 和 Linux Xcursor 文件。
- 16–128 px 实际尺寸缩放，同步调整动画与点击热点。
- 独立保存多套方案；应用后不需要后台常驻。
- 补全常用 Xcursor 指针别名，并提供 Firefox / Chromium Snap 同步工具。
- 类 ChatGPT 网页的简洁界面：主界面只保留「导入素材」与「保存并应用」。

## 安装与启动

已针对 Ubuntu 22.04 / GNOME X11 开发。在源码目录执行：

```bash
bash install.sh
```

安装器使用系统 Python、Tkinter 与 Pillow，缺少依赖时会询问是否通过 APT 安装。请使用普通桌面用户运行，不要用 sudo 运行安装器。安装时不会自动修改鼠标主题。使用 `bash install.sh --no-launch` 可跳过安装后的自动启动。

```bash
kurocursor
```

也可从 GNOME 应用菜单启动。如果当前终端无法识别命令，使用 `~/.local/bin/kurocursor` 或执行 `export PATH="$HOME/.local/bin:$PATH"`。在源码目录中也支持 `bash kurocursor`。

## 使用方式

1. 左侧点选指针用途，右侧直接点击素材。可以从不同主题中组合指针。
2. 选择实际像素尺寸，预览动画并点「保存并应用」。首次保存时输入方案名称。
3. 通过顶部方案选择器恢复其他方案；另存为新方案、整套替换等功能也在方案菜单中。
4. 「导入素材」支持 Ctrl / Shift 多选。导入后出现在「我的素材」中；ZIP 素材包需要先解压。

本仓库为**独立源码版**，不附带第三方游戏角色鼠标素材。系统中已经安装的光标主题仍可直接使用，用户可自行合法获取并导入素材。

![顶部菜单](docs/menu.png)

## Firefox / Chromium Snap 兼容

先保存并应用主题，完全退出浏览器，然后运行：

```bash
kurocursor snap check
kurocursor snap sync
```

也可以从右上角 `⋯` 菜单启动同步终端。兼容脚本同时识别 `content` 和 `content[icon-themes]` 输出格式。同步会在确认后创建本机生成、未经商店签名的纯光标内容包，通过 Snap `icon-themes` 接口共享素材，可能需要 sudo。包内没有可执行应用或 hooks，不修改个人浏览器资料，不断开现有主题接口，不关闭沙盒。同步后重新打开浏览器。修改方案或尺寸后需要再次同步。

`kurocursor snap remove` 仅移除本工具的本地主题提供包。Wayland、其他桌面环境及 Flatpak 尚未验证；网页主动使用 CSS `cursor: url(...)` 指定的图像不会被系统主题覆盖。

## 文件与卸载

- `~/Apps/KuroCursor/`：应用。
- `~/.local/bin/kurocursor`：启动命令。
- `${XDG_CONFIG_HOME:-~/.config}/kurocursor/`：用户素材、方案及原始设置备份。
- `~/.icons/`、`${XDG_DATA_HOME:-~/.local/share}/icons/`：生成的主题。

如需卸载，可先通过菜单恢复 GNOME 默认指针或首次应用前的设置。如果安装过 Snap 兼容层，先执行 `kurocursor snap remove`，再卸载：

```bash
bash ~/Apps/KuroCursor/uninstall.sh
```

卸载应用不会删除用户素材、方案、生成的主题和 GNOME 设置。

## 开发测试

Ubuntu 下安装 `python3-tk`、`python3-pil`、`libxcursor1`、`xvfb`、`xauth`。测试会在临时目录生成原创 CUR/ICO/ANI/Xcursor 样本，不下载素材，不修改真实桌面设置。

```bash
KUROCURSOR_NATIVE_TEST=1 /usr/bin/python3 test_kurocursor.py
xvfb-run -a /usr/bin/python3 test_gui.py
xvfb-run -a /usr/bin/python3 test_popups.py
```

仓库包含 GitHub Actions 回归测试配置。CI 无法代替实际 Ubuntu / Firefox Snap 显示验证。

## 版权与许可证

本项目是独立的非官方工具，最初源于将《蔚蓝档案》鼠标主题移植到 Ubuntu 的需求。感谢 [Maki 的 Blue Archive Cursors](https://github.com/makipom/BlueArchive-Cursors)。

页首 Blue Archive 标志引用自 [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Blue_Archive_EN_logo.svg)，相关商标归其权利人所有，仅用于说明项目灵感来源。本项目与游戏官方无隶属、授权或合作关系。仓库不包含第三方鼠标素材包或角色图片。

KuroCursor 自身的开源许可证尚未确定。公开发布前需确认授权，详见 [版权声明](NOTICE.md)。

[版本更新记录](CHANGELOG.md)
