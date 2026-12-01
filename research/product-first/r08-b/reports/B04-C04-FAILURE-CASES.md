# B04-C04 失败案例

例子来自固定决策 K 的实际融合排名。没有观察到的类别不出现在计数里。

- C2_EMPTY_WITH_KNOWN_POSITIVE：32。
- EXPLICIT_CONFLICT_IN_TOP_K：12。
- FUSION_DROPPED_KNOWN_POSITIVE：1。

```
{"dataset": "b04-c02.1-L1", "kind": "EXPLICIT_CONFLICT_IN_TOP_K", "slice": "c01-u01|ROMANTIC_MATCH", "candidateIds": ["c01-u42"], "k": 10}
```

```
{"dataset": "b04-c02.1-L1", "kind": "EXPLICIT_CONFLICT_IN_TOP_K", "slice": "c01-u02|ROMANTIC_MATCH", "candidateIds": ["c01-u42"], "k": 10}
```

```
{"dataset": "b04-c02.1-L1", "kind": "FUSION_DROPPED_KNOWN_POSITIVE", "slice": "c01-u22|ROMANTIC_MATCH", "candidateIds": ["c01-u21"], "k": 10}
```

```
{"dataset": "b04-c02.1-L2", "kind": "EXPLICIT_CONFLICT_IN_TOP_K", "slice": "c01-u01|ROMANTIC_MATCH", "candidateIds": ["c01-u42"], "k": 10}
```

```
{"dataset": "l4b-EQUAL-L1", "kind": "C2_EMPTY_WITH_KNOWN_POSITIVE", "slice": "rcbf8947628b863e89872", "k": 5}
```

```
{"dataset": "l4b-EQUAL-L1", "kind": "C2_EMPTY_WITH_KNOWN_POSITIVE", "slice": "r04e1883deebdeacf6d53", "k": 5}
```

```
{"dataset": "l4b-EQUAL-L1", "kind": "C2_EMPTY_WITH_KNOWN_POSITIVE", "slice": "r280a77b20c9a4f1429ed", "k": 5}
```

`publishesMatch=false`。

