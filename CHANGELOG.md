# Changelog

## 0.5.0 — source-only repository edition

- Prepared a standalone repository without third-party cursor bundles or character artwork.
- Preserved the v0.5.0 UI and conversion/storage/Snap engines; the source selector now handles installations without optional bundled themes.
- Made the installer tolerate absent optional examples and retain existing local materials.
- Replaced external-asset test dependencies with generated geometric fixtures, and added a GitHub Actions regression workflow.
- Added source-only bilingual documentation and synthetic-material screenshots.

## 0.5.0 — original local edition

- Replaced native Tk menubar and comboboxes with ChatGPT-inspired rounded selectors and a compact ellipsis tools popup.
- Updated neutral palette, cursor cards, focus/hover states, and preview panel.
- Added scrollable popups with keyboard navigation and outside-click dismissal.
- Kept desktop titlebar, file chooser, and confirmation dialogs native.
- No changes to cursor conversion, saved-scheme storage, or Snap compatibility engine.
- Added popup interaction tests and updated screenshots.

## 0.4.0

- Simplified visual hierarchy, compact theme/size controls, and clearer selected material and role indicators.
- Kept the two-button workflow, saved schemes and real-size animation previews.
- Fixed recognition of both `content` and `content[icon-themes]` Snap connection formats.
- Added `kurocursor` command with browser synchronization subcommands and an interactive terminal entry in the Tools menu.
- Preserved the v0.3.0 theme format and the original install paths.
- Added bilingual repository documentation and third-party notices.
