# B04-E1/E2 证据审计

程序检查引用是否存在、归属是否为 A 或 B、目的是否允许、以及支持或冲突是否引用了已确认事实。
语义蕴含没有外部裁判，标记 EVIDENCE_ENTAILMENT_UNVERIFIED。
被拒绝的假设不进入 comparisonStatus，也不被补写成另一个状态。

```
{
  "UNCONFIRMED_USED_AS_FACT": 1
}
```

`publishesMatch=false`。
