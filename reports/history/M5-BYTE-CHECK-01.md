# M5-BYTE-CHECK-01 ｜ 跨平台字节判定反例

2026-12-18 UTC · PARTIAL / PENDING。云端单写续接，仅核对共享状态、用既有输入做离线对照和准备规范建议。用户已告知外审完成，本轮读取的交接入口尚未显示本次裁定正文。暂不登记通过或驳回。可独立复核以下检查。

V3.0.9 批准提交 6d6ddd7dda3eea33d4d8bc913fdd31342bd7423d，树 00b439fad467e087bb1628b5a768415074d4cb3c，清单 SHA-256 9a8b929a9e79a0dd6d13f59b1992e22b1721650fea2dec400b58bbedbd756c03。治理 8f20744b7430f0d24fbcf1c8a018e590ebe44378，报告输入 8c818ebfd47f7a652930a7222e03ab84de9b2bdb，树 4774de8b1bffc8cd5cf322102ea9e92e61e02aeb，加载 45 文件 17 记录。原件指纹沿用 M5-PC-VERIFY-01。

## 实测及复核方法

对六件历史原件 X 与对应 Windows 输出 Y，先判全字节相同。仅当 X 末尾为 LF 且前一字节非 CR，并且 Y 完全等于 X 去掉末尾 LF 后拼接 CR LF 时，单列末尾 CR 差异。其余一律拒绝。Python 内存检查退出 0。

- 原件自身对照 6/6 精确相同。Windows 实物 6/6 属末尾 CR 差异，精确相同 0/6。
- 每件 Y 各自构造六个独立反例。删除末尾 CR LF、追加 LF、前置 UTF-8 BOM、末尾再插入一个 CR、首字节后插入空格、首个 ASCII 数字改为 0（原为 0 则改 1）。36/36 拒绝。合成反例仅用于分类检查，无原件写回。
- 本次未执行正式验证器的回归测试，未重跑生成、浏览器、CI 或发布。无新增运行链接、Artifact 或到期日。

## 规范建议与交接

建议 CI、手工生成、恢复及电脑端统一在启动前固定 OPENBLAS_NUM_THREADS=1、OMP_NUM_THREADS=1、PYTHONHASHSEED=1234，留存实测线程池、平台、依赖与原始摘要。进程成功后仍逐件核验，出现偏差即停止并私存失败原件。换行分类仅作诊断，不自动放行。当前端独立完成任务，只有本机专属动作才需切换。以上未写入治理规则。

仅新增 reports/history/M5-BYTE-CHECK-01.md 与 reports/evidence/M5-BYTE-CHECK-01/checks.json，更新 reports/latest.md、reports/index.json。待取得独审原文后追加结论，再按授权推进。保留本机断网、Git 附录、浏览器及工具覆盖、最终验收和权威切换门槛。
