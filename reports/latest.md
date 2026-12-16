# M4-A-SINGLE-CONFIG-01 ｜ M4-A 单账号配置阻塞与治理验证

2026-12-16 UTC · PARTIAL / NOT_READY。治理补强及阻塞证据可独立复核，M4-A 配置未完成。M4-B 未授权。

## 实际管理检查

用户授权配置、保护规则、治理补强和归档。按用户通报 G36、G37 适用例外 M4-RC1-SINGLE-20261216，仅 rc1 一次，最迟 2026-12-30 05:29:43 UTC 失效。未取得独立登记原件。单账号没有技术身份隔离，必须由用户本人手动审批。

首先读取仓库变量列表，GitHub 返回 HTTP 403 Resource not accessible by integration，命令在设置前停止。单独读取 M1C_ENABLE_RELEASE 前后均为 403。八项实值未知，不能确认开关为 false，未发出任何管理写请求。上次预检状态未当作当前值。两次环境列表均为空，环境变量接口 404，当前无该环境，无法验收配置后的无覆盖条件。规则集列表、main 及批准迁移分支的有效规则均为空。未验证发布器可合法创建 rc1。未试推标签、代批或发布。

## 人工补齐及复验顺序

1. 管理员在 Settings → Secrets and variables → Actions → Variables 首先设 M1C_ENABLE_RELEASE 为 false，保存并重新打开确认。其余七项及完整目标值见[配置表](https://github.com/Jay-Y-G/Math-Map/blob/8f20744b7430f0d24fbcf1c8a018e590ebe44378/governance/RELEASE.md)，只在仓库层设置。无法确认开关时停止。
2. Settings → Environments 创建 m1c-release。唯一审批者为用户本人，允许本人手审，关闭管理员绕过。Selected branches and tags 仅添加类型 Tag 的 migration-v3.0.9-g04-release-request-1，无其他规则。核对环境层无八项同名变量。
3. Settings → Rules → Rulesets 为 main 和批准迁移分支禁止删除及强推。限制请求标签系列创建，仅批准写者可创建精确目标。独立禁止更新和删除，候选标签同样防替换和删除。复核有效规则、绕过范围和发布工作流 contents 写权限，确认允许合法创建 rc1。平台不能精确限制时保持阻塞，不以全局绕过或试推验证。重新采集设置回读，独立验收前保持关闭，M4-B 另需用户授权。

## 治理与证据

报告输入 9fe628fb54a22263fbc4f2dc838f06a9386059a1。治理输入 31af6cf1e44a4684dd87699d625578f929aecb4f，tree 57edd32cc9b06ef327baedfa3bda45142c52daf3。[治理提交](https://github.com/Jay-Y-G/Math-Map/commit/8f20744b7430f0d24fbcf1c8a018e590ebe44378) 为 8f20744b7430f0d24fbcf1c8a018e590ebe44378，tree 58c762910e8ac875ac79f53c497938822271c9c0，远端回读匹配。仅修改 governance/reports.py、test_reports.py、RELEASE.md。验证七项基线字段、类型、摘要格式、日历日期，最新项与批准 Git 对象和固定版本及 Seed1 绑定，历史允许合法差异。Python 3.12.14 运行 `python3 -B -m unittest discover -s governance -v` 16/16 通过，`reports.py --load` 输入快照 19 文件 6 条记录通过。没有合并、恢复、数学测试或 CI 重跑。

工程 V3.0.9，commit 6d6ddd7dda3eea33d4d8bc913fdd31342bd7423d，tree 00b439fad467e087bb1628b5a768415074d4cb3c。清单 9a8b929a9e79a0dd6d13f59b1992e22b1721650fea2dec400b58bbedbd756c03，权威 9d9ecd500d7d8bd163966db194e681c061a532355f2040ee2df554690256f936。main、迁移、CI、诊断及 Seed1 引用前后一致。

[正式 CI 49529349195](https://github.com/Jay-Y-G/Math-Map/actions/runs/49529349195/attempts/2) Attempt 2 成功。唯一 [Artifact 16966591049](https://github.com/Jay-Y-G/Math-Map/actions/runs/49529349195/artifacts/16966591049) 41,290,231 字节，SHA-256 f55b6e06687816681f326c3d671145636f18bcc3e9c2b26e998c7fdfd4a60a74，未过期。仅复核服务端元数据。

本轮仅追加本历史报告和[派生收据](https://github.com/Jay-Y-G/Math-Map/blob/engineering-reports/reports/evidence/M4-A-SINGLE-CONFIG-01/checks.json)，同步 latest.md 和 index.json。收据 SHA-256 为 4c67d94052561d5db469d61b174500a27fd5810f269240335bf926648aa2b155。报告提交及回读结果外附。
