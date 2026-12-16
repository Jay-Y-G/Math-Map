# M4-PREFLIGHT-01 ｜ 发布环境与权限预检（部分完成，管理权限阻塞）

2026-12-16 UTC · BLOCKED · NOT_READY

## 范围和实测

仅获准 M4-A，未获准启用发布、推送请求标签或实际发布。沿用 V3.0.9 原批准提交 6d6ddd7dda3eea33d4d8bc913fdd31342bd7423d、tree 00b439fad467e087bb1628b5a768415074d4cb3c、manifest 9a8b929a9e79a0dd6d13f59b1992e22b1721650fea2dec400b58bbedbd756c03、独立审查锚 85eced759728704fa6395d88f92387a756216b1bb8e848bd1b0f079daeda7561（8292 bytes；本执行端尚未取得原收据字节）。独立审查已通过 M3 和报告机制。无恢复、CI复跑、源码改动或发布。原正式 [run 49529349195 attempt 2](https://github.com/Jay-Y-G/Math-Map/actions/runs/49529349195/attempts/2) completed/success，唯一 [Artifact 16966591049](https://github.com/Jay-Y-G/Math-Map/actions/runs/49529349195/artifacts/16966591049) 仍有效，41290231 bytes，digest sha256:f55b6e06687816681f326c3d671145636f18bcc3e9c2b26e998c7fdfd4a60a74，到期 2026-12-30 05:29:43 UTC。复用已独立验收的原件，不重复构建。原所有工程分支/两个标签保持，Seed1 七资产登记与原收据相符，公开可见 Release 仅 seed1 与历史备份；request-1 及 rc1 标签不存在。隐藏 draft 仍须由有权限身份确认。

## 实际管理权限阻塞

仓库元数据显示 admin=true，但连接器拒绝环境、部署策略、环境变量、仓库变量及 Actions permissions 读取（400）；main protection 读取 403 Resource not accessible by integration；rulesets 可见列表空，不能据此证明全部保护不存在。required reviewers、禁止自审、禁止管理员绕过、精确 tag 部署范围、八变量实际值均 UNKNOWN。未尝试写入管理设置，不宣告 M4-A 通过。原发布工作流使用 environment m1c-release，contents:write/actions:read；原 publisher 按已审核 run ID 下载命名 Artifact，并不硬绑 attempt/Artifact ID，因此发布前和人工审批时均须重核 attempt 2、唯一资产 ID、digest。无新的发布运行。

## 最小续接方案

由用户掌握仓库管理设置，指定一个实际 tag 写者（未来 M4-B），另一个真实 GitHub 身份作为 required reviewer；同身份的不同 AI 不是技术隔离。先核对现有环境、审批权限、draft、branch/tag 保护、Actions policy 及变量，保留既有保护。用户配置 m1c-release：required reviewer、Prevent self-review、禁止 admin bypass、Selected branches and tags 仅 Tag migration-v3.0.9-g04-release-request-1。如无法实现真实权限隔离或有冲突，停止并提交裁决。核对七项固定值及发布开关，M4-A 不启用 true；确认环境/仓库同名变量无冲突、无可绕过门。Codex 可在授权下做只读管理 API 能力检查、协助用户回读配置和提交后续独立报告；本报告由当前协调端单一写入，不并发。用户保存独立原收据；本端只持有外部哈希锚。M4-A 完成须提交实际配置证据，另获 M4-B 用户授权才可启用发布并推唯一请求标签，不得手工 Release 绕过工作流。AGENTS.md 留待独立治理任务。

## 公开机器证据

[preflight.json](https://github.com/Jay-Y-G/Math-Map/blob/engineering-reports/reports/evidence/M4-PREFLIGHT-01/preflight.json) SHA-256 bdd9343e5725c6f34ce904bb686a09e58d003045c396c9027e620e524d9edb07。本收据为公开侧实际查询结果及预期配置，非已配置权限证明。原报告和协议不改。
