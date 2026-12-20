# M5-PC-PACK-01 ｜ Windows 集中验收交接包

2026-12-20 UTC · PASSED / PENDING。仅指私有工具包组装及交付。根据用户要求整合本机待办，未启动电脑端或变更工程。12 月 18 日 FIX1 补丁复审已通过，范围为允许安排 Windows 技术验证。

输入 V3.0.9 批准提交 6d6ddd7dda3eea33d4d8bc913fdd31342bd7423d，树 00b439fad467e087bb1628b5a768415074d4cb3c，清单 SHA-256 9a8b929a9e79a0dd6d13f59b1992e22b1721650fea2dec400b58bbedbd756c03。候选 e72aa3930e97ffc1d7b00213cda28b5644e3c5e5，树 f3f734aee47a59e4fff286af58e4dca8234e4997。报告输入 39626ce229703a5cf4f984616b489927023b8b60，树 4262495f71c81f569c54308d38a4ad586d8edaa6，53 文件 21 记录。

## 交付与验证

私有 ZIP 53418 字节，SHA-256 6cf14dbcf455e51818444ee3181d3a79ec0def77e038abbe11c888ff20e66497。17 个成员 CRC 通过，六个候选文件逐字节比对 Git 对象，Windows x64 CPython 3.13 的八项 wheel 摘要取自 PyPI。已验证所有者私有且下载回读完全一致。含本机入口、依赖锁、分步收据、可选冷备与 Git 检查、人工检查表及回传包生成器。

Linux 解压演练仅调用跨平台组件。用本地 R1 三卷重组 Git 和资产，恢复 245+13，Git 历史镜像和冻结报告增量 12 引用、35 文件通过。以 Linux 试验准备记录接入生成，三阶段 14 件及两池检查通过，输出收据包和原始产物包复读成功。首次试图从错误工作目录启动演练，已改用正确目录执行。没有将试验结果当作本机验收。

## 边界和交接

未执行 Windows wheel 安装、批处理、Windows 原生生成、Edge、真实断网或本机冷备。需用户启动电脑端，重连、断网及 Git 附录由用户另选。保留分页、视觉、R2-local 和最终独审。无自动切网、重启、外传、发布或权威切换。无新 CI、Artifact 或期限。

仅新增 reports/history/M5-PC-PACK-01.md 和 reports/evidence/M5-PC-PACK-01/checks.json，更新 reports/latest.md 与 reports/index.json。下一任务 M5-PC-RUN-01 按交接说明在新隔离目录执行。异常停下保存，交还云端后再安排独审。
