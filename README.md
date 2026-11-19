# AI 推理性能实测

中文静态站，收录 NVIDIA GB10 和 RTX PRO 5000 / 6000 上不同 TP、NUMA 和通信配置的模型实测。报告提供短提示吞吐、完整基准表、部署参数、测量数据和性能图。

## 预览

直接打开 `public/index.html`，或将 `public/` 作为静态网站目录上传。所有站内资源使用相对路径，可以部署在域名的子路径下。运行站点无需构建工具或后端服务。

## GitLab Pages

默认分支更新时，GitLab CI 安装依赖、重新生成站点并将 `public/` 发布到 Pages。部署成功后，可在 GitLab 项目的 **Deploy → Pages** 查看站点地址。

## 更新报告

使用 Python 3.10 或更新版本。

```bash
python3 -m pip install -r requirements.txt
python3 import_archive.py /path/to/rtx6kpro/deployments
python3 build.py
```

`catalog.py` 定义首页和报告页的精选测试批次、数值及图表引用。`public/evidence/` 保存脱敏后的归档；站点渲染会将已收录附件转换成可用链接。原始性能图采用实验归档中的 PNG。缺图条目由构建脚本生成 HTML 性能卡，PNG 由 Chromium 在 1050 × 720、2× 像素密度下截图 `#poster` 得到。修改相应数据或样式时请重新截图。

各数据表保留原报告的测量口径。`C` 表示请求并发，吞吐卡片展示合计输出 token/s。有多轮独立值时使用 `/` 并列显示。容量受限及未测档位在报告中标注。
