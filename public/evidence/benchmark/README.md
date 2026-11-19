# 部署基准测试流程

从 `ds41-flash-pro5000-tp8` 提取的公共流程，使用运行中容器自带的
`/opt/lil/bench/llm_decode_bench.py`。运行机需要 Python 3 和 Docker CLI；
Python 编排及汇总只用标准库。不会启动、调参或重启模型服务。

## 测试矩阵与口径

默认五轮，每轮顺序测试以下项目；每个 decode 上下文单独启动工具，预热 15 秒，
各并发等级全并发就绪后测量 30 秒。长上下文等待就绪最多 600 秒，避免 32 条长输入
排队 prefill 时被旧工具的 60/180 秒默认超时误判。EOS、循环检测、容量和并发异常照常记录。

| 项目 | 上下文／输入目标 | 并发 |
|---|---|---|
| 短提示 decode 基线 | 0 额外填充（原部署实际约 91 tokens） | 1,2,4,8,16,32 |
| 长上下文 decode | 4K、32K、128K 场景 | 1,2,4,8,16,32 |
| 冷 prefill | 8K、32K，client ISL/TTFT | 1 |

沿用 temperature=1、工具默认 top_p（现有 v0.7.9 为 .95）、respect EOS、
max_tokens=8192、exact /tokenize 校准、关闭硬件监控与 resume。前缀缓存行为沿用上游：
每次工具运行使用独立 run ID；同一轮同一上下文可能共享前缀。这是稳态 decode 比较，
不据此推断冷 prefill 或无共享前缀时的 KV 容量。输出含推测解码接受率影响，
CSV 同时保留 verifier steps/s、accepted length、有效并发及队列数据。

### 128K 上限

K=1024，128K 输入为 131072 tokens。当前 DS4.1 服务的 **总上下文上限也是 131072**；
原工具会跳过 `context + max_tokens > max_model_len` 的格子。流程对 128K 场景使用
`min(131072, model_context_limit - max_tokens - context_margin)`，默认输入目标为
**121856 tokens（119K）**，预留 8192 输出及 1024 校准余量（上游 exact 容许 0.5% 误差）。
manifest 和汇总同时保存场景标签、输入目标及 usage 实际输入，不能把该结果写成“完整 128K 输入”。

需要严格 128K 输入时加 `--strict-contexts`，并在服务确实支持更长上下文后传入对应
`--model-context-limit`（如 262144）。此参数仅描述已部署服务，不修改服务；必须与实际配置一致。
所有上下文使用相同输出上限，避免为 128K 单独缩短输出导致频繁结束／重新 prefill。
五轮固定窗口内输入会随生成增长，EOS 后可能补发请求；TPOT 也受输出内容影响，
不能把差异完全归因于 attention 成本。

## 使用

将公共目录和部署目录一起复制到服务所在机器，在仓库根目录运行。
KV budget 必须使用该次启动日志中的实际 shared logical KV tokens；以下值来自 tuned K7 脚本，
不是所有启动通用值。测试期间让服务保持空闲，配置、时钟及其他负载保持一致。

```bash
# 先检查计划：无 Docker 调用、不写文件、不发推理请求
python3 deployments/benchmark/run.py /cache/context-new-run \
  --kv-budget 5722954 --dry-run

# 完整矩阵，默认五轮；两个目录均须是新目录
python3 deployments/benchmark/run.py /cache/context-new-run \
  --kv-budget 5722954 --local-dir deployments/benchmark/results/context-new-run

# 快测：一轮或较少并发
python3 deployments/benchmark/run.py /cache/context-quick \
  --kv-budget 5722954 --rounds 1 --concurrency 1,4,8

# 替换模型或容器
python3 deployments/benchmark/run.py /cache/other-new-run \
  --container other-model --model other-model --host http://127.0.0.1:8000 \
  --kv-budget 6000000 --model-context-limit 262144 --strict-contexts
```

原入口已委托公共流程，保留测试顺序及容器内输出文件名：

```bash
bash deployments/ds41-flash-pro5000-tp8/bench.sh /cache/legacy-new-run
bash deployments/ds41-flash-pro5000-tp8/bench-tuned-k7.sh /cache/tuned-new-run 5722954
```

`legacy` 是一组 context=0 梯度及 prefill；`tuned` 额外保留 C1/C4/C8 复测和
C2/C16/C32 复测。新入口默认 `full`，每轮包含全部上下文与 prefill。
不指定 `--local-dir` 时使用公共目录下 UTC 时间命名的 `results/` 子目录。
旧部署脚本现在要求显式指定新容器目录，避免覆盖历史结果；同名目录即失败。

## 产物与解读

每项保留原始 JSON、完整日志，manifest 保存计划、全部命令和退出状态；
`samples.csv` 保存每轮指标及异常，`summary.md` 按同一输入目标和并发汇总各轮中位数，
并列出相对 context=0 的合计 TPS 和 TPOT 变化。冷 prefill 原始统计在 `prefill*.json`。
工具失败后保留已产生的数据，并把尚未运行的 decode 项标为缺失。
容量跳过、循环、错误、预热超时或并发不足的格子不会生成正常中位数；任一轮无效则整格 INVALID，
返回非零退出码。计划中的 KV 超预算格子会显示在 manifest；不会悄悄降低并发。

- TPOT(ms)：`inter_token_latency_avg × 1000`，每请求 `(最后 token 时间 - 首 token 时间)/(输出 tokens - 1)`，不含 TTFT。
- TPOT p50/p90：请求平均 TPOT 的分位数，再跨轮取中位数；C1 样本很少。
- 单请求 TPS：`output_tps_per_user_avg`，来自每请求 TPOT 倒数的平均；不等于合计 TPS / C。
- 合计 TPS：`aggregate_tps`，稳态窗口所有请求的输出吞吐；保留上游计数来源。
- SSE chunk 间隔可能含多个推测输出 token，不能当成 TPOT；完整请求延迟只适用于已完成请求。
- 请求 TPOT 覆盖已观察到的生成段（含窗口就绪前的 decode），合计 TPS 只覆盖稳态窗口，两者时间口径不同。

可单独汇总已有目录（无 manifest 时直接读取 `decode*.json`，无法验证计划缺失项）：

```bash
python3 deployments/benchmark/summarize.py deployments/ds41-flash-pro5000-tp8
python3 -m unittest discover -s deployments/benchmark -p 'test_*.py'
```

完整默认矩阵仅 decode 计量就有 60 分钟，加上预热、长输入 prefill、等待排空会更久。
本流程的建立与离线验证不代表已执行新的 GPU 基准。
