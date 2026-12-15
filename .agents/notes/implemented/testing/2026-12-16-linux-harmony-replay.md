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

## 设备请求诊断

沿用本次运行耗时页，默认关闭网络采样。轻量档只在端侧按有限类别记请求结果、耗时和接收量。详细档向已选电脑发送一次性随机的 16 位十六进制标识并取 RCP 计时。网关只在来源、身份与需要的 CSRF 核验通过后，随成功的普通 output 响应返回同一标识、单调接收时刻、核验时刻、准备响应时刻、压缩前和发送体长度。它不产生新接口或持久日志。切档递增代次并清空 96 项环形记录，旧请求不能重新填入内容。跨端时钟只按请求区间约束，网关准备响应不证明业务受理或上屏。

相比统一写入日志或第三方遥测，内存窗口不需要轮转清理和上传身份字段，代价是进程退出后不保留，流式响应与文件旁路只能得到端侧信息。参考 [Python 单调时钟](https://docs.python.org/3/library/time.html#time.monotonic_ns)、[W3C 追踪上下文](https://www.w3.org/TR/trace-context/)与本机 SDK 的 RCP TimeInfo。当前私有短标识只关联一次请求，不宣称兼容完整 W3C traceparent。

## 证据用途

[复现方式](../../../../scripts/perf/README.md)涵盖隔离套接字开销、短时资源压力、异常退出和离线报告。延迟按真实样本计算。主对照与附加丢包专项分开，避免因某一档退化而更换统计样本。只将合成数字和限定类别送入图表，缺失设备数据直接列为受阻。
