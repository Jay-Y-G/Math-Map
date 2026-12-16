# M3-CI ｜ 正式 CI 单次复跑与 Artifact 核验

2026-12-16 UTC · 执行端通过 · 可交独立外审，尚未验收


## 授权与执行事实

仅授权先封存首次接入证据，再对 Run 49529349195 的失败 Job 152489247534 复跑一次并核验产物。首次包包含 33 份文件。[Attempt 2](https://github.com/Jay-Y-G/Math-Map/actions/runs/49529349195/attempts/2) 的 [Job 153182893003](https://github.com/Jay-Y-G/Math-Map/actions/runs/49529349195/job/153182893003) 成功。正式 push 事件、migration/v3.0.9-g04-ci、m1c-ci.yml 和批准提交一致。仅生成 Actions 运行记录、产物和隔离归档，未变更源码、引用、工作流或发布内容。

[正式 Artifact 16966591049](https://github.com/Jay-Y-G/Math-Map/actions/runs/49529349195/artifacts/16966591049) 为 41,290,231 字节，SHA-256 为 `f55b6e06687816681f326c3d671145636f18bcc3e9c2b26e998c7fdfd4a60a74`。命令行重定向返回 Forbidden，GitHub 连接器取回同一资产并匹配服务端摘要。未再次触发 CI。

五片、描述符、合并包及 20 个目标与 3 个声明逐字节匹配首次恢复。合并包 41,343,645 字节，SHA-256 为 `1cf8953e55ad4798c58d0357b70eb0684f1db5ea7451d268040b9fba44de949e`。13 项退出码均为 0，原始 JSON 仅 13 个 seconds 值不同。下列测试和描述符来自正式产物，verification.json 是执行端原始核验收据。

## 风险与下一步

原失败根因仍未知。GitHub 标注产物到期时间为 2026-12-30 05:29:43 UTC。受控归档不在公开分支。建议外审复核运行绑定、分片及清单。M4 须另行授权，未启动。

## 输入工程基线

- version `V3.0.9`
- commit `6d6ddd7dda3eea33d4d8bc913fdd31342bd7423d`
- tree `00b439fad467e087bb1628b5a768415074d4cb3c`
- manifest_sha256 `9a8b929a9e79a0dd6d13f59b1992e22b1721650fea2dec400b58bbedbd756c03`
- authority_sha256 `9d9ecd500d7d8bd163966db194e681c061a532355f2040ee2df554690256f936`
- core_lock_sha256 `40fecff1d90121d93d2413368683ea63f958aa9b8a42cc7dc5b7cd041e242cfd`
- seed_tag `migration-v3.0.9-g04-seed1`

## 公开机器证据与 SHA-256

- [generated-descriptor.json](https://github.com/Jay-Y-G/Math-Map/blob/engineering-reports/reports/evidence/M3-CI/generated-descriptor.json) `72e26d9d0843a30de0dcd1c73052edbe0a7ce9fe2396115ca80e96df00ba649c`
- [scoped-results.json](https://github.com/Jay-Y-G/Math-Map/blob/engineering-reports/reports/evidence/M3-CI/scoped-results.json) `c02786f5d51b18004a26f22a5d8e68de10f53bf5616bd666d2cf55df96a20caf`
- [verification.json](https://github.com/Jay-Y-G/Math-Map/blob/engineering-reports/reports/evidence/M3-CI/verification.json) `a694936e8497a412993d9d3faa70f7bbb04ec7a3a5ad2aed664c93d7ed68aa5f`
