# Agent Note: 分开验证正文协议与隔离网络

Status: implemented

## Problem

终端投影耗时不能证明设备已完成绘制，主机网络整形也可能误伤当前任务。需要在不读取聊天数据的条件下定位重复传输和正文恢复。

## Decision

[协议回放](../../../../scripts/perf/replay.cjs)通过管道连接实际 Python 投影与去除类型后的 ArkTS 阅读器。只保留匿名标识、阶段、长度和一致性。增长序列用真实查询解析器验证。[隔离校准](../../../../scripts/perf/netem.py)在新用户及网络命名空间内仅使用合成 TCP 端口。每次验证两个方向确有字节，进程退出销毁隔离环境。设备、业务路径与合成记录分组。

## Alternatives considered

宿主接口整形会波及非测试任务。受控代理和 Go 流限速适合应用故障，但丢弃流中的字节不等价于分组重传。独立 Linux 命名空间和 netem 可测内核重传，但无法代表真机 tsnet 或 DERP。现有本机阅读基准保留用于投影测量。参见 [netem](https://man7.org/linux/man-pages/man8/tc-netem.8.html) 和 [网络命名空间](https://man7.org/linux/man-pages/man7/network_namespaces.7.html)。

## Consequences

依赖 Linux 支持非特权命名空间，失败时不降级到宿主接口。正文恢复的设计和回退见[正文笔记](../bug-fix/2026-12-16-harmony-body-recovery.md)。合成结果不能替代 HDC 和设备帧记录。
