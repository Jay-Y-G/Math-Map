# ACCESS-01 ｜ 首次接入、洁净恢复与专项回归

2026-12-16 UTC · 执行端通过 · 可交独立外审，尚未验收


## 授权与执行事实

归档编号为本次补录所分配。仅授权只读 GitHub 和隔离恢复。检出迁移分支批准提交，使用 Linux x86_64、CPython 3.13.5 和 PyPI 哈希锁定依赖。匿名下载 Seed1 四片，拼接 26,413,123 字节，SHA-256 为 `c2524fa7d40c2e8bf3e7f95d077e7615452cf68035a5cd680ed896ffe75af515`。未使用预生成包或私有输入。文件写入仅限隔离副本、依赖、测试、打包及收据，源码工作树洁净，无远端写入。

Git 211 项、Seed 14 项、重建 20 项及迁移 13 项共 258 项校验通过，回归后复验通过。两份 HTML 均为 `d94c6800131f391c3332c054a7590009e772ca0082fa0dea79cc08e7fc5a2c63`。权威结构含 2584 节点、6176 关系，严格依赖无环。权威检查、V274–276 和 V301–309 共 13 项全部退出 0。五片、描述符和整包与诊断结果一致。

## 运行记录与限制

本轮本地运行无 Actions 产物。查阅[原失败 Job](https://github.com/Jay-Y-G/Math-Map/actions/runs/49529349195/job/152489247534)及[诊断运行](https://github.com/Jay-Y-G/Math-Map/actions/runs/49558591885)，诊断摘要 ID 16886284733。原 Job 第七步退出 1，恢复日志未上传，根因未知。初始代理及 ensurepip 问题通过获准联网和隔离 uv 环境解决。

六条历史审核状态缺失，另有结构检查范围警告。未验证完整历史、浏览器、生长和私有恢复。结构通过不构成数学证明审查。原建议为另行批准单次复跑，后续见 M3-CI，勿重复。下列三件为首次归档原件，含当时的运行状态。

## 输入工程基线

- version `V3.0.9`
- commit `6d6ddd7dda3eea33d4d8bc913fdd31342bd7423d`
- tree `00b439fad467e087bb1628b5a768415074d4cb3c`
- manifest_sha256 `9a8b929a9e79a0dd6d13f59b1992e22b1721650fea2dec400b58bbedbd756c03`
- authority_sha256 `9d9ecd500d7d8bd163966db194e681c061a532355f2040ee2df554690256f936`
- core_lock_sha256 `40fecff1d90121d93d2413368683ea63f958aa9b8a42cc7dc5b7cd041e242cfd`
- seed_tag `migration-v3.0.9-g04-seed1`

## 公开机器证据与 SHA-256

- [evidence.json](https://github.com/Jay-Y-G/Math-Map/blob/engineering-reports/reports/evidence/ACCESS-01/evidence.json) `fe93e28123a909eef2dd03139e9ff8ffebf3863997ad42ca15c66bad105885fe`
- [generated-descriptor.json](https://github.com/Jay-Y-G/Math-Map/blob/engineering-reports/reports/evidence/ACCESS-01/generated-descriptor.json) `72e26d9d0843a30de0dcd1c73052edbe0a7ce9fe2396115ca80e96df00ba649c`
- [results.json](https://github.com/Jay-Y-G/Math-Map/blob/engineering-reports/reports/evidence/ACCESS-01/results.json) `49c300a174e8f75f35c5e2384b8736c6f9caedfe59bddda8c840ce969914f345`
