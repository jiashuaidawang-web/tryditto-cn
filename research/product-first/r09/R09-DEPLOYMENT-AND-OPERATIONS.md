# R09 Deployment and Operations

版本：`r09-deployment-and-operations-0.1`

## 1. 环境

| 环境 | 用途 | 匹配 |
| --- | --- | --- |
| local | 开发 | LEGACY 或 mock；付费默认关 |
| ci | `v4-ci.yml` 演进 | 测试库 |
| integration | 隔离集成 | V5_INTEGRATION_TEST 仅隔离 DB |
| research | R08-B 资产 | 无生产写 |
| staging/预发 | 验收 | 非生产数据 |
| production | 用户 | **LEGACY_ONLY** 直至 GO |

## 2. 拓扑（MVP）

```mermaid
flowchart TB
  Web[H5 web] --> App[aiditto-app monolith]
  App --> PG[(PostgreSQL)]
  App --> Q[(Qdrant optional)]
  App --> GW[Model Gateway module]
  GW --> Prov[LLM Providers]
  App --> Worker[Async workers same JVM or sibling]
  Ops[Admin/Metrics] --> App
```

扩展触发：求解超时 → Matching Worker；Embedding 回压 → 重建 Worker；非先拆微服务网。

## 3. 运维能力

监控/日志/任务追踪/成本告警/备份恢复回滚/密钥轮换。  
Actuator 健康检查；outbox lag 告警；预算耗尽告警。

## 4. 备份与回滚

PG 定期备份；Flyway 前向迁移；功能开关回滚（集成模式、网关 kill、V5 发布旗标）。

## 5. OPEN

OD-OPS01 具体托管商与容器编排；OD-OPS02 Redis 引入时机（本轮不强制）。
