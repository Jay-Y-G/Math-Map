# M5-R1-01 ｜ V3.0.9 公开候选版隔离恢复与重建复核

2026-12-16 UTC · PASSED / PENDING。G39 已限定验收 M4，用户批准启动 M5-R1。本次按独立审查端网络受限时的备用路径执行。Codex Cloud 在同一云主机及执行身份下新建隔离目录，未复用开发工作树、既有缓存、Drive、历史测试包或 Actions Artifact。执行结果可交核心设计端复核，尚无独立 R1 验收结论。

## 输入与方法

报告基线 424e17a8d6cf71ad475c81ba35dc7f571159303b，治理工具 8f20744b7430f0d24fbcf1c8a018e590ebe44378。治理和报告检出位于恢复目录之外。工程输入仅有无凭据获取的[公开 Git 提交](https://github.com/Jay-Y-G/Math-Map/commit/6d6ddd7dda3eea33d4d8bc913fdd31342bd7423d)及 [rc1 预发布 484686794](https://github.com/Jay-Y-G/Math-Map/releases/tag/migration-v3.0.9-g04-rc1)的 13 件附件。没有触发运行或产生新 Artifact。原 [CI 49529349195](https://github.com/Jay-Y-G/Math-Map/actions/runs/49529349195/attempts/2) 的 Artifact 16966591049 仅为溯源，登记到期 2026-12-30 05:29:43 UTC。

- rc1、request-1、Seed1 标签及迁移分支均指向 6d6ddd7dda3eea33d4d8bc913fdd31342bd7423d。非浅克隆，git fsck --full 通过。树 00b439fad467e087bb1628b5a768415074d4cb3c 的 226 个普通文件逐路径及 blob 校验通过。211 原始、13 迁移、1 清单，另有与父提交一致的根 math_graph_latest.html，SHA-256 901d0a1c4f9d7edd640f9c73af293a95b722824f07fb7baaac8515159676578f，未纳入恢复。
- Git 和发布清单字节相同，外部 SHA-256 9a8b929a9e79a0dd6d13f59b1992e22b1721650fea2dec400b58bbedbd756c03。13 件匿名下载共 68,004,586 字节，与发布登记集合、长度和摘要一致。回执核对批准提交、清单、原 CI、release 模式及 G33 摘要 85eced759728704fa6395d88f92387a756216b1bb8e848bd1b0f079daeda7561。仅核对摘要绑定，未取得 G33 受控原件。
- 新 HOME、临时目录及虚拟环境。Debian 13 x86_64，glibc 2.41，CPython 3.13.5，zlib 1.3.1。五项核心依赖从 PyPI 禁用缓存新下载，按锁哈希验证后离线安装，pip check 通过。版本与轮子指纹见收据。清空继承环境后在沙箱内执行。

## 实测

| 项目 | 结果 |
|---|---|
| Seed | 4 片，26,413,123 字节，17 个成员，SHA-256 c2524fa7d40c2e8bf3e7f95d077e7615452cf68035a5cd680ed896ffe75af515 |
| Generated | 5 片，41,343,645 字节，23 个成员，SHA-256 1cf8953e55ad4798c58d0357b70eb0684f1db5ea7451d268040b9fba44de949e |
| 预生成恢复 | 两个描述符、合并包、ZIP CRC 和成员路径、大小、SHA-256 均匹配。每包含 3 个重复许可声明 |
| 源码重建 | 单独新建根目录，只传 seed-dir，重新生成 20 项。重打包 5 片及描述符与 rc1 逐字节一致 |
| 目录复核 | 两条路径的 245 个原始成员和 13 个迁移文件通过官方复验，独立脚本另含清单共 259 项，集合及字节完全一致 |
| 权威及 HTML | 权威 9d9ecd500d7d8bd163966db194e681c061a532355f2040ee2df554690256f936，两份正式 HTML 均为 d94c6800131f391c3332c054a7590009e772ca0082fa0dea79cc08e7fc5a2c63 |
| 预生成恢复目录上的回归 | 权威校验、V274–276、V301–309 全部退出 0。2584 节点、6176 关系、281 模块，3391 条严格关系无环 |

无工程执行失败。权威结构检查有 0 个错误、7 条警告，含 6 条历史审核状态缺失与 1 条结构检查边界提醒。未验证全部证明或消除历史引用和部分证明队列。两路径使用同一平台和批准脚本，未证明跨平台一致性。

## 证据与交接

[公开证据目录](https://github.com/Jay-Y-G/Math-Map/tree/engineering-reports/reports/evidence/M5-R1-01) 含派生 r1.json、tree.json、crc.json、inventory.json 和原始 results.json。收据 SHA-256 9d9b980f03d58d2d377b7f76abedf7ac5e26caa59b9afd6b6e458c358adc54b5。受控 M5-R1-01.zip 共 204,389,492 字节，SHA-256 9b9ed0b1efaeb10e2e371c6430b0599009be1307fdf49d46ed9fe8b25fa558fb。解压后离线校验通过。包内含公开历史 bundle、原始下载、五个轮子、命令与脚本、原日志和测试输出，未公开上传。

仅向报告分支追加本历史和五件证据并更新 latest.md 与 index.json。未改工程分支、数学权威、发布开关、标签、Release 或工作流。请独立端按外部锚复算原件，必要时在另一主机重放。保留 R2-local 全量 3425 成员及受控伴随档案、非 Drive 冷备、历史 14 项回放、完整增长生成、Windows 真实浏览器验证和其余原门槛。治理集成、main 合并和权威切换另行审议，未获授权。
