# M5-IMPLEMENT-01-FIX1 ｜ Windows 清单键与冻结门禁复审

2026-12-18 UTC · PARTIAL / PENDING。沿用原候选实施授权，云端单写，仅修正接入问题及测试，提交独立复审。

输入 V3.0.9 批准提交 6d6ddd7dda3eea33d4d8bc913fdd31342bd7423d，树 00b439fad467e087bb1628b5a768415074d4cb3c，清单 SHA-256 9a8b929a9e79a0dd6d13f59b1992e22b1721650fea2dec400b58bbedbd756c03。输入报告 8f5d79045a0e078ef85093fd7fa0675e6b6eb1f5，51 文件 20 记录。候选父提交 37e0d2d4be1c26513b2710e374843607e69c18b6，树 b79af257bf595ae341b6c10e80fd0e00faeac4fa。

## 原候选独审

15:42 UTC 裁定限定通过。Linux 14 件、22 项测试、当前 R3 离线演练、完整父版差分和报告重组获核实。失败留存仅限本地。正式页独审仅静态核对，交互依据开发端内存加载收据。交接机制属于流程约定。Windows 接入须修正后复审。

## 本轮实测

原候选模拟 Windows 路径时，权威文件查询抛出 KeyError。候选 e72aa3930e97ffc1d7b00213cda28b5644e3c5e5，树 f3f734aee47a59e4fff286af58e4dca8234e4997，已远端回读。仅修改 migration/restore_public.py 及 governance 下 archive_delta.py、frozen.py、test_candidate.py、M5.md。清单和档案键用 POSIX，外部路径校验不放宽。运行前核对四项版本，退出时核对两个库各自的 OpenBLAS 和所有池线程数。

python3 -B -m unittest discover -s governance -v 通过 25/25。PureWindowsPath 模拟读取 245 条，覆盖写入器及生成文件键、非法路径、缺池和版本漂移。Linux 独立小程序调用 NumPy 和 SciPy，实测两池各 1，前轮三阶段池收据复读通过。未重复完整生成及历史验收。版本检查不等同于安装包哈希验证，其他库目录布局可能被拒绝。

仅新增 reports/history/M5-IMPLEMENT-01-FIX1.md 和 reports/evidence/M5-IMPLEMENT-01-FIX1/checks.json，更新 latest.md 和 index.json。未改批准原件、权威或工作流，无新 CI 链接、Artifact 或期限。下一步独审补丁后再安排 Windows 原生生成。保留真实浏览器、文件导航、断网、分页、视觉及 R2-local 门槛。未合并、发布或切换。
