# M5-REPLAY-14-01 ｜ 完整历史回放

2026-12-17 UTC · PASSED / PENDING。用户要求暂时分开电脑端步骤并继续推进。本次限定于云端现有隔离副本中的历史回放与证据归档，可交独立外审。R2-local 仍为 PARTIAL。

## 基线

V3.0.9，批准提交 6d6ddd7dda3eea33d4d8bc913fdd31342bd7423d，树 00b439fad467e087bb1628b5a768415074d4cb3c，批准清单 SHA-256 9a8b929a9e79a0dd6d13f59b1992e22b1721650fea2dec400b58bbedbd756c03。治理 8f20744b7430f0d24fbcf1c8a018e590ebe44378，报告输入 da7185d638cb7cde97275c3d13de36d815f9cbaf，加载 37 文件 13 记录。回放输入为前次全量恢复目录，原包 SHA-256 cfe5db51e0d21e9df44ca605ec7c8c349707d7f2e2987af19321a171d4dcf0ab。

## 实测

旧清单 3114 项均匹配全量清单中对应项，另有 311 项。按原回放规程使用 symbolic 与 skip-inventory 参数，独立在执行前后逐文件验证完整路径集合、大小、SHA-256 和无符号链接，3425 项均符合先前实解清单及两份历史哈希映射。全量树未重复解包。构建使用新输出目录。

Linux、Python 3.12.14、SymPy 1.14.0、mpmath 1.3.0。02:07:52 至 02:08:50 UTC，退出 0，标准错误为空。两项构建、权威结构、九份证书检查、五项回归、三项历史恢复与父版检查、存储测试及符号算例共 14 项通过。逐项记录与封存的 Windows Python 3.14.4 结果一致，正式 HTML 及三项实验产物实算摘要一致。记录中仅平台和 Python 版本字段存在差异。本轮未运行 Windows、浏览器或完整增长生成。

## 交接

公开变更仅 reports/history/M5-REPLAY-14-01.md、reports/evidence/M5-REPLAY-14-01/checks.json、reports/latest.md、reports/index.json。派生摘要见 checks.json，实际命令、原结果与校验脚本在私有证据包，已核对远端文件摘要及未共享状态。无 Actions 运行、链接、Artifact 或到期日。未改原工程、数学、main、治理或发布状态。

等待外审，建议后续单列增长生成与原产物比对，并保留用户介质、Windows 实机及浏览器、独审工具额外验证、最终迁移与权威切换门槛。未发生跨端写权转移。
