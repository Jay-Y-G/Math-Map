# M4-A-SINGLE-CONFIG-01-FOLLOWUP ｜ M4-A 人工配置补证与外审交接

2026-12-16 UTC · PARTIAL / PENDING。补充 M4-A-SINGLE-CONFIG-01，保留[原阻塞记录](https://github.com/Jay-Y-G/Math-Map/blob/501ac8d40d780004d050aec1972e6c2a34c86b80/reports/latest.md)。可交独立外审，尚未验收。发布开关在用户截图中为 false。M4-B 未授权。

## 用户配置与执行端只读核对

用户在 GitHub 设置页面完成人工配置。本次仅核对并追加报告。治理输入 8f20744b7430f0d24fbcf1c8a018e590ebe44378。V3.0.9 工程提交 6d6ddd7dda3eea33d4d8bc913fdd31342bd7423d，tree 00b439fad467e087bb1628b5a768415074d4cb3c，清单 9a8b929a9e79a0dd6d13f59b1992e22b1721650fea2dec400b58bbedbd756c03，权威 9d9ecd500d7d8bd163966db194e681c061a532355f2040ee2df554690256f936。

- GitHub API 于 2026-12-16T11:04:41.148058+00:00 回读四组 active 规则。main 和批准迁移分支均有禁止删除及强推的有效规则。请求系列与 rc1 禁止更新、删除。request-1 的创建例外仅仓库所有者，其他匹配请求禁止创建。环境仅允许精确 request-1 Tag，唯一审批人为用户，允许本人手审，禁止管理员绕过。
- 仓库与环境变量 API 均为 HTTP 403。用户界面显示环境变量为空、仓库共十项。截图提供许可、两个目标标签、运行 ID 和关闭开关，用户另复制提交、清单及独审摘要。八项与上次收据目标逐字符串相等。此处没有 API 变量实值或独审原件验证。
- [正式运行 49529349195](https://github.com/Jay-Y-G/Math-Map/actions/runs/49529349195/attempts/2) 仍为 Attempt 2 成功。唯一 [Artifact 16966591049](https://github.com/Jay-Y-G/Math-Map/actions/runs/49529349195/artifacts/16966591049) 服务端摘要 sha256:f55b6e06687816681f326c3d671145636f18bcc3e9c2b26e998c7fdfd4a60a74，回读时未过期。未重跑 CI、恢复工程、修改治理或触发发布。

## 限制与交接

当前规则未限制 rc1 创建，批准工作流声明 contents 写权限。未实测发布身份创建能力，也不能据此认定只有发布器可创建。单账号无技术身份隔离。M4-RC1-SINGLE-20261216 限一次，最迟 2026-12-30 05:29:43 UTC 失效。请独立审查端复核原件、变量及发布路径。须另获用户授权才能进入 M4-B。

仅新增本报告及[脱敏收据](https://github.com/Jay-Y-G/Math-Map/blob/engineering-reports/reports/evidence/M4-A-SINGLE-CONFIG-01-FOLLOWUP/receipt.json)，同步 latest.md、index.json。收据 SHA-256 为 324ee6f888de0215333bbdc08e4fb59da00bc026051fdd91f3d3e07697d56343。报告加载首次因输出管道提前关闭中断，改为完整输出后通过。提交与远端回读另附。
