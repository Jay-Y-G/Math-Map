# M4 发布治理选择与复核手册

下表保留原预检时的方案比较。沿用 [M4-PREFLIGHT-02](https://github.com/Jay-Y-G/Math-Map/blob/55e3bef9e9d23693936514ca9596e3eebbc79a39/reports/history/M4-PREFLIGHT-02.md) 的快照，不推断实时状态。环境缺失、只有所有者、五项未设、未见有效保护。M4-A 仍阻塞。默认推荐双账号。

| 比较 | A 双身份审批 | B 单账号人工授权（仅限下述例外） |
|---|---|---|
| 防误操作 | GitHub 拒绝发起者自审，独立账号把关 | 等待本人手动确认，可拦误触，无法阻止本人跳过外审 |
| 信任边界 | 防同一触发者自批，管理员仍可能改设置 | 同一凭据控制配置、请求和审批，账号失陷可破坏全部平台控制 |
| 可行性 | 需真实第二人、独立凭据和可用环境规则 | 可沿用现有工作流，但与现行禁止自审要求冲突，需正式例外 |
| 操作成本 | 一次邀请、每次协调两人 | 无需新账号，每次人工传递凭证、核验并留档 |
| 长期维护 | 复核成员、交接与撤权，审批者离线时暂停 | 每次复核例外有效期、外部记录与账号安全，审计负担更高 |

## M4-RC1-SINGLE-20261216 · 一次性例外

按用户通报的 G36 独审及 G37 授权登记，M4-A-SINGLE-CONFIG-01 仅获配置与核验权限。因当前只有一个账号，限下表批准基线、request-1 和 rc1 的一次候选请求，最迟 2026-12-30 05:29:43 UTC 失效。撤销、输入漂移、原件无法核对或已用即停止，不续用至下一次请求。授权来源、签发时间和撤销状态以独立受控登记为准，本说明不替代原件。

唯一 Required reviewer 为用户本人，允许同一身份手动审批，无技术身份隔离。必须禁止管理员绕过，部署只允许下表精确请求 Tag。禁止 AI 代批。仅允许对请求标签的创建授予唯一获批写者所需例外，更新与删除仍需独立保护。核查候选标签的有效规则及工作流写权限，禁止通过试推或实际发布测试。权限不足或无法证明保护时停止。

开关须先显式关闭并回读，再按下表配置仓库层变量，环境层不得重名。配置通过、验证器退出码和本例外均不授予发布权限。单账号检查仍保守返回阻塞。M4-A 须独立验收，M4-B 须用户另行授权。到期后重新评估双身份方案。

## 共用准备清单（获准配置后）

1. 只使用 [批准工作流](https://github.com/Jay-Y-G/Math-Map/blob/6d6ddd7dda3eea33d4d8bc913fdd31342bd7423d/.github/workflows/m1c-release.yml) 所在提交。治理提交不可作请求目标。Settings → Rules → Rulesets 先评估现有规则。保护 main 和批准迁移分支，限制删除及强推。对请求 Tag 系列限制创建、更新和删除，确认仅指定写者可创建目标，复核所有绕过角色。单独保护候选标签，确认发布工作流可合法创建且不可替换，不能以开放全局绕过解阻。若个人仓库无法限定所需角色或规则阻断工作流，停下交裁决。
2. Settings → Environments → New environment → m1c-release。取消 Allow administrators to bypass configured protection rules。Deployment branches and tags 选择 Selected branches and tags，唯一规则类型 Tag，名称完整等于下表请求值。无分支、额外标签或通配。按所选方案配置 Required reviewers，保存后独立回读。此门只作用于引用环境的 job，不能阻止管理员修改规则或直接创建 Release。
3. Settings → Secrets and variables → Actions → Variables。保留既有匹配值，补缺前验证授权。为避免同名覆盖，本候选沿用上轮仓库层八项方案，环境层不重复。若按迁移说明使用环境层，需先审定作用域和生效时机，禁止双写。不得放入秘密。开关在准备期仅允许显式 false，未设虽不能通过原脚本，仍算未配齐。

| 键 | M4-A 目标 |
|---|---|
| M1C_ALLOW_ORIGINAL_PROVENANCE_IDS | true（保留既有用户许可前提） |
| M1C_APPROVED_COMMIT | 6d6ddd7dda3eea33d4d8bc913fdd31342bd7423d |
| M1C_APPROVED_MANIFEST_SHA | 9a8b929a9e79a0dd6d13f59b1992e22b1721650fea2dec400b58bbedbd756c03 |
| M1C_REVIEWED_RUN_ID | 49529349195 |
| M1C_INDEPENDENT_REVIEW_SHA | 85eced759728704fa6395d88f92387a756216b1bb8e848bd1b0f079daeda7561 |
| M1C_APPROVED_REQUEST_TAG | migration-v3.0.9-g04-release-request-1 |
| M1C_APPROVED_RELEASE_TAG | migration-v3.0.9-g04-rc1 |
| M1C_ENABLE_RELEASE | false |

## A · 独立账号

用户指定唯一具备写入权限的请求人。Settings → Collaborators 为另一独立人员提供最低可用读取权限，避免不必要的写权限。仅指定该独立账号为 Required reviewer，勾选 Prevent self-review。核对两者数字 ID、实际请求发起者和审批记录。多人列表不能当作全员会签。审批人无法到场即暂停。

## B · 例外的一般前提

现行 migration/RESTORE.md 仍有效。仅在用户和核心设计端分别明确批准替代规则并归档后，才可另行授权配置。不得降级已有双账号环境。拟由唯一账号作为唯一 Required reviewer，允许本人手动审批，保留禁止管理员绕过及精确 Tag。平台若无法实现该等待点则停止。外部审查端不持有发布凭据，直接取得证据并在独立受控位置保存决定。本人核对回执后方可人工确认，禁止脚本代批。此流程没有技术身份隔离。

例外记录至少包含任务 ID、例外理由、适用单次请求、用户决定和核心设计决定的独立来源、签发及失效 UTC、输入指纹、禁止范围、撤销状态。未明确同意、资料不可得、超期或输入变化均失效。方案批准与 M4-B 授权分开，不以会话摘要或自填哈希代替原件。第二身份可用后优先恢复 A 并重新验收。

## 只读复核与停止条件

先按 AGENTS.md 加载报告。在仓库根执行，默认仅使用已固定的 02 收据。

```
python -B governance/release_check.py --mode dual
python -B governance/release_check.py --mode single
```

获准复查实时配置时追加 `--live-writer LOGIN`（替换为拟写者，需 gh 已认证）。只请求 GET，检查账号权限、单一审批者、环境保护、精确策略及八变量，输出不含变量实值。退出 0 仅表示双账号配置子集匹配，2 表示阻塞或单账号提案，3 表示证据缺失或 API 未知。若接口未返回禁止绕过字段，必须另取界面证据，不能推定通过。工具不验证外部签批、有效规则集、实际触发者、draft 或资产，需独立复核。

两案均须在 M4-A 独立验收和用户另授 M4-B 后才有发布窗口。请求前及审批时核对原件、标签和隐藏草稿无冲突、原树、清单、独立收据、成功 run 的 attempt 2、唯一 Artifact 16966591049、41290231 bytes、SHA-256 f55b6e06687816681f326c3d671145636f18bcc3e9c2b26e998c7fdfd4a60a74、到期 2026-12-30 05:29:43 UTC。原发布程序不硬绑 attempt 和资产 ID。仅在授权窗口由用户控制开关，唯一写者提交一次精确请求。异常时拒绝待批任务、关闭开关并核查在途运行，不能假定改变量可取消已排队任务。结束后关闭并回读，核验候选资产与匿名下载，另交独立外审。不得重推、重跑或手工替代。

参考 [环境设置](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments)、[部署保护](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments)、[环境 API](https://docs.github.com/en/rest/deployments/environments)、[部署策略 API](https://docs.github.com/en/rest/deployments/branch-policies)。
