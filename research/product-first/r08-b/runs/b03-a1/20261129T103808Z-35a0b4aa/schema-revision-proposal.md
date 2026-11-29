# 实验协议提案：valueState 与 ConflictRelation

这不是对 R04 的修改，也不是数据库结构。

## valueState

认识论状态回答「这句话是不是用户说出来的」。取值状态回答「目标值本身是否已经确定」。

建议的实验取值：KNOWN、UNKNOWN、UNDETERMINED、NO_PREFERENCE、WITHHELD、NOT_APPLICABLE。

D08「要朋友还是要恋爱，我还没选」是一条已经说出的未决定，不是缺失资料。C04「对方住得远近我还不知道」是条件值未知。两者都不应只用一个 UNKNOWN 概括。

## ConflictRelation

C05 可以同时保留「尽快定下来」和「这半年不进入任何关系」，再用一条冲突关系连接它们。两条原始表达不必合并成一个 Claim。冲突关系只作为本研究提案，时间范围是否构成严格逻辑矛盾仍可仲裁。
