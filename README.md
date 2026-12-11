# Shadowrocket Smart Routing

通用性、稳定性、兼容性优先。面向中国大陆网络分流场景，不绑定代理供应商、节点名称或个人账户。去广告模块独立维护。

## V0.1 候选配置（2026-12-11）

[配置文件](candidate/sr_smart_routing_v0.1.conf) · [Raw HTTPS 导入](https://raw.githubusercontent.com/lok347/shadowrocket-smart-routing/main/candidate/sr_smart_routing_v0.1.conf)

**候选版，尚未完成真机验证，不是稳定版。** Shadowrocket → 配置 → + → 粘贴 Raw 地址；保留旧配置，出现异常即切回。配置不带自动更新地址，不会自动覆盖原配置。

基于用户原配置的静态审计：780 条规则去除 3 条完全相同的重复项，保留 777 条及原有顺序；21 处相反策略覆盖暂不调整。原本的 DNS、IPv6 及局域网配置保持不变；个人 MITM、重写、上游自动更新地址移除。原 AppleNews RULE-SET 仍引用可变化的远端文件，未锁定版本。原基准测试的 1,474 个域名模拟样本中有 1,252 个无法静态判定，不代表网络成功率。

## 实证验收

使用同一设备、网络、节点和测试时段，原版与候选版交错测试；记录成功率、失败类型、P50/P95 延迟和回归。测试表见 [acceptance.csv](tests/acceptance.csv)。先验证支付、微信、Apple 服务、局域网、常见国际服务和去广告模块兼容性；不要同时调整 DNS 和节点。不要上传账号、完整请求日志或个人配置。

## 自动审计

```sh
python -m unittest discover -s tests -v
python scripts/routing.py candidate/sr_smart_routing_v0.1.conf --report audit.json
python scripts/routing.py candidate/sr_smart_routing_v0.1.conf --upstream --report audit.json
```

[Actions](https://github.com/lok347/shadowrocket-smart-routing/actions)：提交、PR、手动触发执行静态测试；每日 08:35 (UTC+8) 比对上游规则并生成报告。只读，不会修改配置或发布未经验证的新版本。每周三审核是拟定发布节奏；稳定版必须经过实测和人工审核，未通过则不更新。专项 AI、Apple、GitHub 等规则后续独立实验。尚无稳定版和一键自动更新捷径。

## P0 服务级回归（2026-12-11）

[服务主机清单](tests/service_hosts.csv) 包括国内、Apple、AI、开发、媒体、通信及财经服务。OpenAI 和 Apple 相关测试以官方网络文档为依据；其余标为人工选取。服务主机只是测试样本，不是自动写入代理或直连规则的名单。

```sh
python scripts/service_audit.py candidate/sr_smart_routing_v0.1.conf tests/service_hosts.csv --report service-audit.json
```

静态模型列出域名匹配前可能命中的 IP/GEOIP/远端规则策略；只要可能同时出现 DIRECT 和 PROXY 即标为 conditional，不把未知情况误判成确定路由。skip-proxy 仅标为候选 bypass。真实 DNS、系统代理行为、WebSocket、UDP、业务登录及下载需设备验证。GitHub Actions 每次主分支提交及定时执行上游在线比对和服务静态分析，不自动更改规则。

上游在线比对 [2026-12-11](https://github.com/lok347/shadowrocket-smart-routing/actions/runs/48702697295)：标准化后均为 777 条，新增 0、删除 0，顺序和 General 一致。上游 SHA256: `de5bdee037ab272b8547baeca746e1e6fc07197bc6fbb57c64e97c85a089830a`。这是该次下载的证据，不代表当前或未来文件固定。候选配置维持不变。

## 来源和许可

候选规则改编自 [Johnshall / Shadowrocket-ADBlock-Rules-Forever](https://github.com/Johnshall/Shadowrocket-ADBlock-Rules-Forever)（源于 h2y 的 Shadowrocket-ADBlock-Rules 及其贡献者），原始配置 [sr_top500_whitelist.conf](https://github.com/Johnshall/Shadowrocket-ADBlock-Rules-Forever/blob/release/sr_top500_whitelist.conf)。规则按 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) 发布，见上游 [LICENSE](https://github.com/Johnshall/Shadowrocket-ADBlock-Rules-Forever/blob/release/LICENSE)。修改范围为顺序不变的去重、脱敏、移除重写和自动更新地址。AppleNews 外部规则由 [blackmatrix7](https://github.com/blackmatrix7/ios_rule_script) 维护，仅引用未复制。其他上游来源的独立许可及版本锁定仍需复核。项目自编脚本的独立授权待确定。
