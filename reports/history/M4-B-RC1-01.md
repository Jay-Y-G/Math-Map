# M4-B-RC1-01 ｜ rc1 单次候选发布及匿名回读

2026-12-16 UTC · PARTIAL / PENDING。按 G38 获用户单次批准，[rc1](https://github.com/Jay-Y-G/Math-Map/releases/tag/migration-v3.0.9-g04-rc1) 已于 2026-12-16T11:25:08Z 公开为 prerelease，Release ID 484686794。可交独立外审核对发布结果。开关管理 API 返回 403。已通知用户立即关闭并刷新，尚缺本人回读确认。最后一次用户确认值为 true，不能推断已关。

## 范围与执行

批准基线 V3.0.9，commit 6d6ddd7dda3eea33d4d8bc913fdd31342bd7423d，tree 00b439fad467e087bb1628b5a768415074d4cb3c，清单 SHA-256 9a8b929a9e79a0dd6d13f59b1992e22b1721650fea2dec400b58bbedbd756c03，权威 SHA-256 9d9ecd500d7d8bd163966db194e681c061a532355f2040ee2df554690256f936。输入报告 979e5e43f63b65bb2a3eca614141c46d57b419bf。单账号例外 M4-RC1-SINGLE-20261216 已消耗，不得复用。同一账号承担发起和本人手审，没有技术身份隔离。

用户确认八变量、环境、规则、无冲突草稿和初始 false，再亲自确认 true。请求前核对 owner、环境、四规则、Seed1、无冲突标签或草稿。[CI 49529349195 Attempt 2](https://github.com/Jay-Y-G/Math-Map/actions/runs/49529349195/attempts/2) 成功，唯一 [Artifact 16966591049](https://github.com/Jay-Y-G/Math-Map/actions/runs/49529349195/artifacts/16966591049) 41,290,231 字节，SHA-256 f55b6e06687816681f326c3d671145636f18bcc3e9c2b26e998c7fdfd4a60a74。等待审批时复查一致。

仅推送一次 migration-v3.0.9-g04-release-request-1。Git 提示命中预设的所有者创建例外，未绕过环境审批。[Run 49784876656](https://github.com/Jay-Y-G/Math-Map/actions/runs/49784876656) 第一次尝试，[Job 153377218395](https://github.com/Jay-Y-G/Math-Map/actions/runs/49784876656/job/153377218395) 实测 waiting，唯一待批环境 m1c-release。用户告知已批准，GitHub 审批历史返回唯一 owner approved。发布步骤及运行成功。rc1、request-1、Seed1 均指向批准提交。未重跑 CI、改动 main 或数学工程、合并治理、切换权威或启动 M5。

## 核验及剩余事项

原工作流内草稿回读步骤随发布程序成功。执行端另匿名获取全部 13 件公开附件。4 个 Seed1 分片与原始匿名下载、5 个生成分片与归档正式 Artifact、两个描述符与清单序列化、清单与批准文件、传输回执与预期字段及字节均匹配。回执绑定 G33 SHA-256 85eced759728704fa6395d88f92387a756216b1bb8e848bd1b0f079daeda7561、正式 run ID、批准提交和清单。G33 受控原件沿用独立审查方核验记录。

| 合并包 | 字节 | 成员（各含 3 个重复声明） | SHA-256 |
|---|---:|---:|---|
| seed | 26413123 | 17 | c2524fa7d40c2e8bf3e7f95d077e7615452cf68035a5cd680ed896ffe75af515 |
| generated | 41343645 | 23 | 1cf8953e55ad4798c58d0357b70eb0684f1db5ea7451d268040b9fba44de949e |

两个包的 ZIP CRC、成员集合、长度、SHA-256 和首次恢复目录成员原始字节均一致。全部附件指纹和脱敏审批证据见[收据](https://github.com/Jay-Y-G/Math-Map/blob/engineering-reports/reports/evidence/M4-B-RC1-01/checks.json)，SHA-256 553c6b998a39f761aff6f6fd8ba2ecfaf1915e9e2612c676304fc666e03d4f33。离线核验包 SHA-256 92333d9a5f218404d62b20ca6434f5236437f4a90bb187d0335acbd17159b644。仅在报告分支追加本历史及收据，同步 index.json 与 latest.md。报告提交和回读结果另附。

请独立审查端复核开关关停证据、发布与审批绑定、13 件附件和两个合并包。缺失项须补证，禁止重推或重跑。后续迁移及权威变更须另行验收授权。
