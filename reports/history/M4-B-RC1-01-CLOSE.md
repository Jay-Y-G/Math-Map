# M4-B-RC1-01-CLOSE ｜ rc1 发布开关关停补证与独立外审交接

2026-12-16 UTC · PASSED / PENDING。用户本人已确认发布后将 M1C_ENABLE_RELEASE 关闭并确认值为 false。变量接口仍返回 HTTP 403，执行端无法直接验证该值。此记录补齐[原发布报告](https://github.com/Jay-Y-G/Math-Map/blob/3d32d9d3453ed2ae1524520ab578dc7f0f3336ec/reports/history/M4-B-RC1-01.md)中待确认的关停项，原始报告及其收据保持不变。

## 核验结果

本轮仅只读复查和报告归档。[rc1](https://github.com/Jay-Y-G/Math-Map/releases/tag/migration-v3.0.9-g04-rc1) 仍为公开候选预发布，ID 484686794。[发布运行](https://github.com/Jay-Y-G/Math-Map/actions/runs/49784876656) 仅一次，Attempt 1 成功，[审批后执行的 Job](https://github.com/Jay-Y-G/Math-Map/actions/runs/49784876656/job/153377218395) 与原记录对应。标签指向批准提交，13 件附件的名称、大小及服务端 SHA-256 与上轮匿名下载收据全部匹配。本轮未重复下载或触发工作流。

V3.0.9 · commit 6d6ddd7dda3eea33d4d8bc913fdd31342bd7423d · tree 00b439fad467e087bb1628b5a768415074d4cb3c。批准清单 SHA-256 9a8b929a9e79a0dd6d13f59b1992e22b1721650fea2dec400b58bbedbd756c03，数学权威 SHA-256 9d9ecd500d7d8bd163966db194e681c061a532355f2040ee2df554690256f936。原 [CI Attempt 2](https://github.com/Jay-Y-G/Math-Map/actions/runs/49529349195/attempts/2) 和 [Artifact 16966591049](https://github.com/Jay-Y-G/Math-Map/actions/runs/49529349195/artifacts/16966591049) 的发布绑定、本人审批、G33 回执、两包及内部成员核验见[原机器证据](https://github.com/Jay-Y-G/Math-Map/blob/3d32d9d3453ed2ae1524520ab578dc7f0f3336ec/reports/evidence/M4-B-RC1-01/checks.json)。

## 交接

仅在 engineering-reports 新增本历史及[关停收据](https://github.com/Jay-Y-G/Math-Map/blob/engineering-reports/reports/evidence/M4-B-RC1-01-CLOSE/closure.json)，同步 latest.md 和 index.json。收据 SHA-256 5b63aed40c8f6d0e20798590690d842d36ff4e036b5032e57f66206e409d3327。未改配置、源码、标签或 Release。M4-RC1-SINGLE-20261216 已消耗，禁止复用。可交核心设计端独立外审，建议复核开关证据来源及发布绑定。M4 尚待独立结论，M5 与权威切换均未启动，需另行授权。
