# GOV-AGENTS-V1-M4-PLAN-01 ｜ 治理入口与 M4 发布方案

2026-12-16T09:59:40.298513+00:00 · PASSED / PENDING（仅工程建设及方案交付，待独立外审）。M4-A 仍 BLOCKED，未进入 M4-B。单账号例外尚未批准。

## 实际交付

用户授权在 governance/agents-v1 独立实现和测试，不合并。Codex Cloud 为主开发执行端，原 ChatGPT 开发端备用。本轮由电脑端执行。报告输入 55e3bef9e9d23693936514ca9596e3eebbc79a39，复用 M4-PREFLIGHT-02，未重查管理配置。V3.0.9 原提交 6d6ddd7dda3eea33d4d8bc913fdd31342bd7423d，tree 00b439fad467e087bb1628b5a768415074d4cb3c，清单 9a8b929a9e79a0dd6d13f59b1992e22b1721650fea2dec400b58bbedbd756c03，权威 9d9ecd500d7d8bd163966db194e681c061a532355f2040ee2df554690256f936。

- [阶段 A](https://github.com/Jay-Y-G/Math-Map/commit/c544a0bd168eb862de10dcff3517b6f62d383ccc) 新增 AGENTS.md、governance/reports.py 和 governance/test_reports.py。统一加载工程规则、恢复入口与固定快照，核验协议锚、描述符、完整清单、追加历史及最新副本。入口仅在含此文件的分支生效，不保证其他分支或会话自动装载。
- [阶段 B](https://github.com/Jay-Y-G/Math-Map/commit/31af6cf1e44a4684dd87699d625578f929aecb4f) 新增 governance/RELEASE.md、governance/release_check.py 和 governance/test_release.py。治理 HEAD 31af6cf1e44a4684dd87699d625578f929aecb4f，tree 57edd32cc9b06ef327baedfa3bda45142c52daf3。相对批准提交仅新增以上六项。未修改数学数据、研究和表达层、批准清单、工作流、main、迁移分支、Seed1 或 Release。
- [配置手册](https://github.com/Jay-Y-G/Math-Map/blob/31af6cf1e44a4684dd87699d625578f929aecb4f/governance/RELEASE.md) 优先推荐双身份、唯一独立审批者、防自审、禁止管理员绕过和唯一请求 Tag。单账号人工等待与外部独审只能提供流程约束，与现行要求有冲突。须用户和核心设计端分别明确批准例外，另获配置及发布授权。未指定人员或更改任何权限、变量和标签。

## 验证与边界

Python 3.14.4 执行 python -B -m unittest discover -s governance -v，12/12 通过。python -B governance/reports.py 55e3bef9e9d23693936514ca9596e3eebbc79a39 --load 成功读入 17 文件、5 条记录。python -B governance/release_check.py --mode dual 和 --mode single 均离线返回 2，正确识别环境及五项变量缺失。仅以模拟响应测试实时接口路径，未复查线上管理项。工具不证明真实审批、GitHub 有效规则或资产内容，配置通过不能授权发布。

首次本地 fetch 受运行环境限制，改用远端固定提交加载。空行检查修正后通过。首次治理推送连接重置，重试成功，后续 ls-remote 超时，改用 GitHub 接口核对治理 HEAD 及六个 blob，差异 0。未恢复工程或运行正式 CI，无新运行及资产。沿用 [原 attempt 2](https://github.com/Jay-Y-G/Math-Map/actions/runs/49529349195/attempts/2) 和 [Artifact 16966591049](https://github.com/Jay-Y-G/Math-Map/actions/runs/49529349195/artifacts/16966591049)，上次登记到期 2026-12-30 05:29:43 UTC。独立回执仅有既有哈希锚。本轮未取得原件或刷新有效性。

[派生机器证据](https://github.com/Jay-Y-G/Math-Map/blob/engineering-reports/reports/evidence/GOV-AGENTS-V1-M4-PLAN-01/checks.json) SHA-256 46663afca72feeb9f1e21988929e8309ad92d0f872e6621363d35139b73da746。仅追加该证据和 reports/history/GOV-AGENTS-V1-M4-PLAN-01.md，更新 reports/latest.md 与 reports/index.json。报告自己的提交及回读附于交付消息。建议核心设计端从治理 SHA 独立复测并裁决方案，未授权合并、配置或发布。交付回读后本端停止写入。
