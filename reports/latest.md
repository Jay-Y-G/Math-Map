# M4-PREFLIGHT-02 ｜ 发布环境及审批权限补验

2026-12-16 UTC · BLOCKED · NOT_READY ｜ M4-A 未通过。仅执行管理面只读补验及报告归档，未进入 M4-B。

## 实测结果

本机 gh api GET 已认证为公开仓库所有者 Jay-Y-G，admin、push 均为 true。环境列表成功返回 0 项。m1c-release 详情、部署策略和变量均返回 404，与列表一致。环境不存在，因而无 required reviewer、禁止自审、禁止管理员绕过或精确 Tag 限制。管理读取可用，未用写操作测试令牌的设置权限。协作者仅所有者一人，当前无法隔离审批者与请求 Tag 写者。不同设备或 AI 使用同一账户仍是同一身份。

管理员视角下 2 个 Release、0 个 draft，2 个既有标签，无 request-1、rc1 或相应 Release。六条分支均 protected=false，main 保护接口明确返回 Branch not protected，有效规则为空。含上级的 rulesets 列表为空，未见标签规则。旧 tags/protection 返回 404，单凭此项不能证明无保护。Actions 已开启，允许全部 Actions，默认工作流权限 read。按仓库运行列表分页筛选发布工作流为 0 次。未触发任何运行。

## 八项变量

仓库共五项，另两项为 M1C_APPROVED_SEED_TAG 和 M1C_ENABLE_CI，不属于发布八项。环境层全部缺失，无同名冲突。前三项匹配，缺五项。发布开关未设置，未写成 true，也未写成显式 false。[批准工作流](https://github.com/Jay-Y-G/Math-Map/blob/6d6ddd7dda3eea33d4d8bc913fdd31342bd7423d/.github/workflows/m1c-release.yml) 要求该值严格等于 true。触发模式含通配符，不能代替环境精确限制。

| 名称 | 仓库实值 | M4-A 目标 |
|---|---|---|
| M1C_ALLOW_ORIGINAL_PROVENANCE_IDS | true | true |
| M1C_APPROVED_COMMIT | 6d6ddd7dda3eea33d4d8bc913fdd31342bd7423d | 6d6ddd7dda3eea33d4d8bc913fdd31342bd7423d |
| M1C_APPROVED_MANIFEST_SHA | 9a8b929a9e79a0dd6d13f59b1992e22b1721650fea2dec400b58bbedbd756c03 | 9a8b929a9e79a0dd6d13f59b1992e22b1721650fea2dec400b58bbedbd756c03 |
| M1C_REVIEWED_RUN_ID | 未设置 | 49529349195 |
| M1C_INDEPENDENT_REVIEW_SHA | 未设置 | 85eced759728704fa6395d88f92387a756216b1bb8e848bd1b0f079daeda7561 |
| M1C_APPROVED_REQUEST_TAG | 未设置 | migration-v3.0.9-g04-release-request-1 |
| M1C_APPROVED_RELEASE_TAG | 未设置 | migration-v3.0.9-g04-rc1 |
| M1C_ENABLE_RELEASE | 未设置 | false |

## 用户最小配置与复验

1. 在 Settings → Collaborators 确认两个不同的真实账号。由用户选择有推 Tag 权限的唯一写者及具备仓库读取权限的独立审批者。无第二身份就停止。若新增写权限，先评估未保护分支与标签的风险，明确保护方案，避免扩大写入面。
2. Settings → Environments → New environment 创建 m1c-release。启用 Required reviewers，仅选用户指定的独立审批者，勾选 Prevent self-review，取消 Allow administrators to bypass configured protection rules。Deployment branches and tags 选 Selected branches and tags，仅添加 Tag migration-v3.0.9-g04-release-request-1，不加分支或通配符。保存并回读。此门只保护使用该环境的任务，不能阻止管理员改设置或其他路径直接发布。
3. Settings → Secrets and variables → Actions → Variables 保留已匹配三项，按表补齐缺少的五项，开关显式 false。环境中不重复定义。复核独立收据原件、两身份权限、全部配置、保护和 draft，另交证据。任何能力不足或冲突均停止。不得以试推标签验证。

## 输入与未来 M4-B 方案（未授权）

报告基线 91c759d7c40dc2d2dab3ec681e48c800ab79a24f，沿用 M4-PREFLIGHT-01 的 V3.0.9 批准提交及清单（见上表），本次核对 tree 00b439fad467e087bb1628b5a768415074d4cb3c。独立收据 8292 bytes，仅有上表哈希锚，未取得原件。原 [正式 CI attempt 2](https://github.com/Jay-Y-G/Math-Map/actions/runs/49529349195/attempts/2) 仍 completed/success，唯一 [Artifact 16966591049](https://github.com/Jay-Y-G/Math-Map/actions/runs/49529349195/artifacts/16966591049) 为 41290231 bytes，sha256:f55b6e06687816681f326c3d671145636f18bcc3e9c2b26e998c7fdfd4a60a74，2026-12-30 05:29:43 UTC 到期。仅核对元数据，未重建或重验包内容。

仅在 M4-A 补齐、独立复核并取得用户单独 M4-B 授权后，复核以上运行、唯一 Artifact、摘要、期限、目标 refs 和 draft。授权写者在获准窗口启用开关，仅向表中批准提交推一次精确请求 Tag。独立审批者复查发起账号、提交、变量与同一 Artifact 后才可审批。结束或异常立即关闭开关，核验候选 Release、资产及指纹，归档待外审。禁止手工绕过。过期或漂移则停止。

## 交付

仅新增 reports/history/M4-PREFLIGHT-02.md 和 [派生机器收据](https://github.com/Jay-Y-G/Math-Map/blob/engineering-reports/reports/evidence/M4-PREFLIGHT-02/preflight.json)（SHA-256 074b8096f1d38297ee141aacc4029df4871c62badbba7b8e743006832b2407ac），更新 reports/latest.md 与 reports/index.json。原始管理响应不公开。未改设置、工程、数学权威、清单、main 或 Seed1，未恢复、跑 CI、推标签或发布。工程测试不适用。阻塞证据可复核，尚不能提交 M4-A 通过验收。报告提交和实际回读结果另附。
