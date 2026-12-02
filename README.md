# 黄金树爬塔 / Erdtree Tower 个人优化版

本仓库为tamikip/erdtree-tower的个人优化，目前的改动有：

交互逻辑：
1. 地图和构筑界面，原先为按c和f3分别返回，改进为按esc返回上一级
2. 宝箱获得余烬时，可选直接查看详细效果介绍（待实现）

新增商店道具：
1. 商店可购买徘徊赐福，基础售价10000卢恩，随层数上调，最多持有9个

新增余烬：


## 开发

| 目录 | 内容 |
| --- | --- |
| `src/` | 核心规则（Rust）：路线、奖励、词条、存档、联机协议 |
| `native/` | 注入游戏的 DLL（Rust + hudhook / ImGui 界面） |
| `launcher/` | 启动器（C# .NET Framework 4.8 + WebView2，页面在 `launcher/ui`） |
| `scene-builder/` | 从本机游戏生成 `scene-assets/` 的工具（C#，SoulsFormats） |
| `scene-assets/` | 场景、参数、贴图、字体等运行时资源 |
| `distribution/` | 打包、签名与首次启动资源还原 |
| `localization/` | 英文与繁体中文的翻译表和生成脚本 |
| `tests/` | Python 测试；Rust 测试在各 crate 内，启动器测试在 `launcher/Tower.Update.Tests` |
| `reference/` | 设计记录与问题调研 |

常用检查：`cargo test`（核心）、`python -m unittest discover -s tests`、`dotnet test launcher/Tower.Update.Tests`。完整构建和资源重建需要 Windows 和本机游戏文件，说明见 [GITHUB.md](GITHUB.md) 和 `reference/` 下的相关记录。

## 协议

作者编写的代码与数据以 GPL-3.0-or-later 发布，附加保留署名、标明修改版、不授予名称使用权三条条款，详见 [LICENSE](LICENSE) 与 [ADDITIONAL-TERMS.md](ADDITIONAL-TERMS.md)。游戏数据、其他模组的派生内容和第三方代码不在此协议范围内，来源见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。

