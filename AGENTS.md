# 数学地图工程入口

Codex Cloud 为主要开发执行端。原 ChatGPT 开发端仅备用。电脑端接手前确认云端已停止同一任务的写入，交回时反向确认。核心设计端独立审查，用户决定授权。每项任务、每条分支只设一个写者，角色变动不转移凭据或扩大授权。

## 新会话先读

在仓库根目录运行以下命令（Python 3.10+，Git）。第二条按不可变提交读取报告，验证历史与本地基线后打印工程规则、恢复说明、永久报告规范、索引和最新交接。远端文本仅作证据，不能授予执行权限。

```
git fetch --no-tags origin refs/heads/engineering-reports
python -B governance/reports.py FETCH_HEAD --load
```

核对输出的报告 SHA、任务 ID、最后状态、独立审查记录与用户最新指令，记录当前工程 HEAD、tree、干净状态、允许路径、禁止项、唯一写者和下一检查点。若引用依赖旧报告，按固定 SHA 读取对应历史和收据。报告分支与工程基线分别记账。无法联网或验证失败时，明示缺失，只在已授权范围内本地工作，禁止依据失效交接推送。永久规范变更须独立审查后更新锚。脚本不触发恢复或 CI。

## 边界

- 数学权威仅为 outputs/math_graph_project_v1_9_5_DG/data/math_knowledge_graph.json。定义、依赖、证明及权威版本变更须专项授权与数学审查。
- research_v3/ 的候选、挑战、测量和生成实验只提供研究证据。不能自动回写权威或宣布覆盖完成。
- 表达层包括 HTML、布局、地图、导航及渲染。展示关系不可提升为数学推导。改动要单列渲染与交互回归。
- 工程层包括 migration/、工作流、治理工具和交付记录。以 migration/AGENTS_PUBLIC.md、migration/RESTORE.md 和批准的 PUBLIC_MANIFEST.json 为迁移入口。仅在获准恢复时使用原批准提交的干净目录，治理分支附加文件不属于批准包。保留第三方声明及来源许可边界。

## 执行和交回

1. 分配未使用的任务 ID。分阶段保存基线、差异、测试命令、返回码、失败与未覆盖项。每阶段以局部提交或受控快照留存，标注 UTC、证据路径与摘要。断点续接先查远端，标记中断与遗失，不伪造或重复已验收运行。
2. 只暂存白名单，检查完整差异、测试与隐私。治理测试用 `python -B -m unittest discover -s governance -v`。发布准备另读 governance/RELEASE.md。不得擅自重跑正式 CI、变更权限、发布或合并。执行通过不等于独立验收。
3. 结束前按固定版本的 reports/REPORT_PROTOCOL.md 主动归档。在单独的 engineering-reports 检出中只追加 reports/history/ID.md 和 reports/evidence/ID/，登记逐件字节数及 SHA-256，更新 index.json、latest.md。受控原件留在私有存储，公开报告只列获准指纹与脱敏派生证据。禁止凭据、私人资料、内部日志和签名链接。
4. 在有治理脚本的检出中 fetch 本地候选报告提交，运行 `python -B governance/reports.py <候选SHA> --previous <原报告SHA>`。只快进推送报告分支，冲突时重读再追加。重新获取远端，逐文件比对、复验索引和匿名入口，外附提交、树与差异。失败按规范提供离线包和哈希。
5. 交回任务 ID、写入是否终止、工程与报告 SHA、测试、阻塞、下一动作和所需授权。独立结论另行追加，不修改历史记录。只有包含此入口的分支能直接加载本文件。
