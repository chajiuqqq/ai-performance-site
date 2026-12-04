# AI 推理性能实测

中文静态站，收录 NVIDIA GB10 和 RTX PRO 5000 / 6000 上不同 TP、NUMA 和通信配置的模型实测。报告提供短提示吞吐、完整基准表、部署参数、测量数据和性能图。

## 预览

直接打开 `public/index.html`，或将 `public/` 作为静态网站目录上传。所有站内资源使用相对路径，可以部署在域名的子路径下。运行站点无需构建工具或后端服务。

## GitLab Pages

默认分支更新时，GitLab CI 安装依赖、重新生成站点并将 `public/` 发布到 Pages。部署成功后，可在 GitLab 项目的 **Deploy → Pages** 查看站点地址。

## Sites

`.openai/hosting.json` 保存 Sites 项目 ID，更新发布时复用该项目。Sites 静态发布目录为 `dist/`，发布前从已生成的 `public/` 复制：

```bash
python3 -c "import shutil; shutil.copytree('public', 'dist', dirs_exist_ok=True)"
```

通过 Sites 同步源码、保存版本并部署。站点访问权限在 Sites 中设置为公开。

## 更新报告

使用 Python 3.10 或更新版本。

```bash
python3 -m pip install -r requirements.txt
python3 import_archive.py /path/to/rtx6kpro/deployments
python3 build.py
```

`catalog.py` 定义首页和报告页的精选测试批次、数值及图表引用。`public/evidence/` 保存脱敏后的归档；站点渲染会将已收录附件转换成可用链接。原始性能图采用实验归档中的 PNG。缺图条目由构建脚本生成 HTML 性能卡，PNG 由 Chromium 在 1050 × 720、2× 像素密度下截图 `#poster` 得到。修改相应数据或样式时请重新截图。

各数据表保留原报告的测量口径。`C` 表示请求并发，吞吐卡片展示合计输出 token/s。有多轮独立值时使用 `/` 并列显示。容量受限及未测档位在报告中标注。

首页硬件矩阵按 GPU 型号与数量分组，详情页每组模型配置仅保留短提示下单用户 TPS 最高的有效并发。原始单请求读数与精度、引擎、32K 冷 Prefill 来源在 `hardware.py` 中维护；多轮取中位数，不以总吞吐最大值选档。缺失精度不会使用 KV 精度代填，无实测的硬件组合明确标注缺失。

导航栏的 `model-matrix.html` 为模型性能矩阵，按模型名称（不区分大小写）字典排序，包含 Qwen3.6-35B-A3B、Qwen3.8-27B 和已收录实测的模型。表格列为模型、量化格式、GB10、Pro5000、Pro6000；每个 GPU 单元格同时展示 C1 单用户 TPS 与 C8 合计 TPS，并以小标注标明 C1 / C8 及各自 TP。量化格式单独列出，不同精度分别列行。同批多轮先取中位数，各指标再独立选择总 TPS 最高的配置。无实测或精度未注明时显示 `-`，已有实测的数值及精度均链接对应报告。

矩阵复用 `catalog.py` 与 `hardware.py`，`model_matrix.py` 补充归档中未列为首页摘要的有效批次（TP4 NUMA1 与原始权重独立 oneshot A/B）。新增报告时维护来源、精度、轮数与无效档位，并运行 `python3 build.py` 重新生成页面及全站导航。
