"""Render the static reports from the checked-in evidence and performance catalog."""
import posixpath
from html import escape as e
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit

import markdown
from bs4 import BeautifulSoup
from markdown.extensions.toc import slugify_unicode

from catalog import IMAGES, REPORTS

PUBLIC = Path(__file__).parent / 'public'
EVIDENCE = PUBLIC / 'evidence'
FAMILIES = {'pro6000': 'RTX PRO 6000', 'pro5000': 'RTX PRO 5000', 'gb10': 'NVIDIA GB10'}
GITHUB = 'https://gitlab.pintechs.com/cgllm/ai-inference-performance-site'


def page(title, content, prefix='', script=''):
    return f'''<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light">
<title>{e(title)} · AI 推理性能实测</title>
<link rel="stylesheet" href="{prefix}assets/site.css">
{script}
</head>
<body>
<a class="skip" href="#main">跳到内容</a>
<header class="site-header"><div class="wrap header-inner">
<a href="{prefix}index.html" class="brand"><span class="brand-mark" aria-hidden="true">▦</span>AI 推理性能实测</a>
<nav aria-label="主导航"><a href="{prefix}index.html#reports">实测报告</a><a href="{prefix}gallery.html">性能图集</a></nav>
</div></header>
<main class="wrap" id="main">{content}</main>
<footer><div class="wrap footer-inner"><span>AI 推理性能实测</span><a href="{GITHUB}">GitLab 源码 ↗</a></div></footer>
</body>
</html>
'''


def save(path, html):
    target = PUBLIC / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(html, encoding='utf-8')


def number(value):
    if value is None:
        return '未测'
    if isinstance(value, tuple):
        return ' / '.join(number(sample) for sample in value)
    return f'{value:,}'


def archive_doc(path):
    return 'evidence/' + quote(path.removesuffix('.md') + '.html')


def file_link(path, prefix=''):
    return prefix + ('evidence/' + quote(path) if not path.endswith('.md') else archive_doc(path))


def image_tile(title, path, caption, prefix='', entry=None):
    href = prefix + 'evidence/' + quote(path) if entry is None else prefix + f'cards/{entry}.png'
    html = f'<a class="subtle-link" href="{prefix}cards/{entry}.html">HTML 版 ↗</a>' if entry else ''
    return f'''<figure class="image-tile"><a class="image-frame" href="{href}" aria-label="查看原图 · {e(title)}">
<img src="{href}" alt="{e(title)}" loading="lazy" decoding="async"></a>
<figcaption><strong>{e(title)}</strong><span>{e(caption)}</span>{html}</figcaption></figure>'''


def original_tiles(names, prefix=''):
    return ''.join(image_tile(*IMAGES[name], prefix) for name in names)


def fallback_tile(report, prefix=''):
    return image_tile(report['model'] + ' · ' + report['variant'], '', '基于实测数据生成', prefix, report['id'])


def home_card(report):
    metrics = ''.join(f'<div><dt>C{c} 合计输出</dt><dd>{number(report["values"].get(c))}</dd></div>' for c in (1, 8))
    report_id = report['id']
    return f'''<article class="report-card" data-family="{report['family']}" data-tp="{report['tp']}" data-model="{e(report['model'])}">
<div class="card-meta"><span class="badge">TP{report['tp']}</span><time datetime="{report['date']}">{report['date']}</time></div>
<div class="hardware"><span aria-hidden="true">▦</span> {e(report['hardware'])}</div>
<h3>{e(report['model'])}</h3><p class="variant">{e(report['variant'])}</p><p class="topology">{e(report['topology'])}</p>
<dl class="metrics">{metrics}</dl><p class="units">单位 tok/s · C 表示请求并发</p>
<a class="card-link" href="reports/{report_id}.html" aria-label="查看 {e(report['hardware'])} · {e(report['model'])} · {e(report['variant'])} 实测报告">查看实测报告 <span aria-hidden="true">→</span></a></article>'''


def render_home():
    gpu_options = ''.join(f'<option value="{key}">{e(label)}</option>' for key, label in FAMILIES.items())
    tp_options = ''.join(f'<option value="{tp}">TP{tp}</option>' for tp in sorted({r['tp'] for r in REPORTS}))
    models = sorted({r['model'] for r in REPORTS})
    model_options = ''.join(f'<option value="{e(model)}">{e(model)}</option>' for model in models)
    featured = original_tiles(('gb10', 'tp234-html', 'three-way'))
    cards = ''.join(map(home_card, REPORTS))
    content = f'''
<section class="hero"><div class="hero-body"><h1>AI 推理性能实测</h1>
<p>不同硬件和部署拓扑下的模型实测。按硬件、TP 或模型筛选，查看并发吞吐、上下文表现及部署配置。</p>
<div class="hero-links"><a class="button" href="#reports">浏览实测报告 ↓</a><a class="button secondary" href="gallery.html">查看性能图集 →</a></div></div>
<dl class="hero-summary"><div><dt>硬件平台</dt><dd>{len(FAMILIES)}</dd></div><div><dt>实测条目</dt><dd>{len(REPORTS):02}</dd></div><div><dt>归档范围</dt><dd>2026.10–11</dd></div></dl></section>
<section id="reports"><div class="section-heading"><div><h2>实测报告</h2><p>首页展示短提示 Decode。各报告的模型、输入长度和测试口径见详情。</p></div></div>
<div class="filters" hidden><label>硬件 <select id="hardware"><option value="">全部硬件</option>{gpu_options}</select></label>
<label>并行 <select id="topology"><option value="">全部 TP</option>{tp_options}</select></label>
<label>模型 <select id="model"><option value="">全部模型</option>{model_options}</select></label><span aria-live="polite" id="result-count"></span></div>
<div class="report-grid">{cards}</div><p class="notice" id="empty" hidden>该组合暂无实测报告。可以调整筛选条件。</p></section>
<section id="charts"><div class="section-heading"><div><h2>性能图</h2><p>点击预览可打开全尺寸 PNG。</p></div><a class="subtle-link" href="gallery.html">全部图集 →</a></div><div class="gallery">{featured}</div></section>'''
    save('index.html', page('实测报告', content, script='<script defer src="assets/filter.js"></script>'))


def snapshot(report):
    values = report['values']
    rounds = max(len(v) if isinstance(v, tuple) else 1 for v in values.values())
    scale = max(max(v) if isinstance(v, tuple) else v for v in values.values() if v is not None)
    bars = []
    table = []
    flagged = set(report.get('flagged', []))
    for concurrency, value in values.items():
        samples = value if isinstance(value, tuple) else [value]
        lanes = []
        for idx, sample in enumerate(samples):
            if sample is None:
                label = '<span>未测</span>'
            else:
                mark = '（无效）' if concurrency in flagged else ''
                label = f'<span>{number(sample)}{mark}</span>'
            bar = '' if sample is None or concurrency in flagged else f'<i class="bar-fill round-{idx + 1}" style="width:{sample / scale * 100:.5f}%"></i>'
            lanes.append(f'<div class="bar-lane"><div class="bar-track">{bar}</div>{label}</div>')
        bars.append(f'<li><strong>C{concurrency}</strong><div>{"".join(lanes)}</div></li>')
        result = '无效 · ' + number(value) if concurrency in flagged else number(value)
        table.append(f'<tr><th scope="row">C{concurrency}</th><td>{result}</td></tr>')
    legend = '<p class="chart-legend"><span>■ 第 1 轮</span><span>■ 第 2 轮</span></p>' if rounds > 1 else ''
    kv = (f'<p class="kv-note">服务上报逻辑 KV 容量 <strong>{report["kv"]:,} tokens</strong></p>' if report['kv'] else '')
    chart = f'''<div><h3>短提示 Decode 吞吐</h3><p class="muted">合计输出 tok/s · 条长从零起算</p>
{legend}<ul class="bars">{''.join(bars)}</ul>{kv}</div>'''
    table_html = f'<div class="table-scroll"><table><thead><tr><th>并发</th><th>合计输出 (tok/s)</th></tr></thead><tbody>{"".join(table)}</tbody></table></div>'
    return chart, table_html


def render_report(report):
    chart, table = snapshot(report)
    links = ''.join(f'<li><a href="{file_link(path, "../")}">{e(markdown_title(EVIDENCE / path))}</a></li>' for path in report['docs'])
    configs = ''.join(f'<li><a href="{file_link(path, "../")}">{e("/".join(Path(path).parts[1:]))}</a></li>' for path in report['configs'])
    config_display = f'<ul class="doc-list">{configs}</ul>' if configs else '<p>服务参数、镜像、量化和调度设置见下方报告中的配置章节。</p>'
    figures = original_tiles(report['images'], '../') if report['images'] else fallback_tile(report, '../')
    primary = file_link(report['docs'][0], '../')
    dir_link = f'../archive.html#{report["docs"][0].split("/")[0]}'
    content = f'''
<p class="breadcrumbs"><a href="../index.html#reports">← 实测报告</a></p>
<section class="detail-hero"><div class="card-meta"><span class="badge">TP{report['tp']}</span><time datetime="{report['date']}">{report['date']}</time></div>
<h1>{e(report['model'])}</h1><p class="detail-hardware">{e(report['hardware'])} · {e(report['topology'])}</p><p>{e(report['variant'])}</p>
<a class="button" href="{primary}">阅读完整实测报告 →</a></section>
<section class="panel"><div class="section-heading"><div><h2>实测数据</h2><p>{e(report['note'])}</p></div></div><div class="snapshot">{chart}{table}</div></section>
<section class="panel"><div class="section-heading"><h2>部署配置与测试记录</h2><a class="subtle-link" href="{dir_link}">浏览归档 →</a></div>
<div class="snapshot"><div><h3>报告和测试口径</h3><ul class="doc-list">{links}</ul></div><div><h3>配置快照</h3>{config_display}</div></div></section>
<section><div class="section-heading"><h2>性能图</h2></div><div class="gallery">{figures}</div></section>'''
    save(f'reports/{report["id"]}.html', page(report['model'] + ' · ' + report['variant'], content, '../'))


def render_card(report):
    chart, _ = snapshot(report)
    save(f'cards/{report["id"]}.html', f'''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(report['model'])} · 性能图</title><link rel="stylesheet" href="../assets/site.css"></head>
<body class="poster-body"><main class="poster" id="poster">
<p class="eyebrow">AI 推理性能实测 · {report['date']}</p><h1>{e(report['model'])}</h1>
<p class="detail-hardware">{e(report['hardware'])} · {e(report['topology'])}</p><p>{e(report['variant'])}</p>
<div class="poster-chart">{chart}</div><p class="poster-note">{e(report['note'])}</p>
</main></body></html>''')


def markdown_title(path):
    first = path.read_text(encoding='utf-8').splitlines()[0]
    return first.removeprefix('# ').strip() if first.startswith('# ') else path.stem


def render_source(path):
    rel = path.relative_to(PUBLIC)
    prefix = '../' * (len(rel.parts) - 1)
    md = markdown.Markdown(extensions=['tables', 'fenced_code', 'toc', 'sane_lists'],
                           extension_configs={'toc': {'slugify': slugify_unicode}})
    md.preprocessors.deregister('html_block')
    md.inlinePatterns.deregister('html')
    source = path.read_text(encoding='utf-8')
    # Some snapshots use GitHub's single-tilde approximation (e.g. ~242K).
    soup = BeautifulSoup(md.convert(source), 'html.parser')
    for tag in soup.find_all(['a', 'img']):
        attr = 'href' if tag.name == 'a' else 'src'
        url = tag.get(attr, '')
        parsed = urlsplit(url)
        if (tag.name == 'a' and parsed.scheme in ('http', 'https')
                and parsed.hostname and not parsed.hostname.endswith('.invalid')
                and parsed.hostname not in {'localhost', '127.0.0.1'}):
            continue
        if url.startswith('#') and tag.name == 'a':
            continue
        if not parsed.scheme and not parsed.netloc and parsed.path and not parsed.path.startswith('/'):
            normalized = posixpath.normpath(posixpath.join(rel.parent.as_posix(), unquote(parsed.path)))
            if normalized.startswith('evidence/') and (PUBLIC / normalized).is_file():
                link = unquote(parsed.path)
                if link.endswith('.md'):
                    link = link.removesuffix('.md') + '.html'
                tag[attr] = quote(link) + ('#' + quote(unquote(parsed.fragment)) if parsed.fragment else '')
                if tag.name == 'img':
                    tag['loading'] = 'lazy'
                continue
        replacement = soup.new_tag('span', attrs={'class': 'unavailable', 'title': '该附件未收录于静态站'})
        replacement.string = tag.get('alt', '') if tag.name == 'img' else tag.get_text(' ', strip=True)
        tag.replace_with(replacement)
    for table in soup.find_all('table'):
        table.wrap(soup.new_tag('div', attrs={'class': 'table-scroll', 'tabindex': '0', 'aria-label': '可横向滚动的实测表格'}))
    if soup.h1:
        soup.h1.extract()
    toc_tokens = md.toc_tokens
    toc = ''.join(f'<li><a href="#{quote(token["id"])}">{e(token["name"])}</a></li>' for token in toc_tokens if token['level'] == 2)
    if not toc and toc_tokens:
        toc = ''.join(f'<li><a href="#{quote(token["id"])}">{e(token["name"])}</a></li>' for token in toc_tokens[0]['children'] if token['level'] == 2)
    toc_html = f'<details class="doc-toc"><summary>报告目录</summary><ul>{toc}</ul></details>' if toc else ''
    title = markdown_title(path)
    archive_key = rel.parts[1] if len(rel.parts) > 2 else 'reference'
    content = f'''<p class="breadcrumbs"><a href="{prefix}archive.html#{e(archive_key)}">← 测试归档</a></p>
<article class="document"><h1>{e(title)}</h1><p class="doc-meta"><a href="{quote(path.name)}" download>下载 Markdown ↓</a></p>{toc_html}{soup}</article>'''
    save(rel.with_suffix('.html'), page(title, content, prefix))


def render_archive(sources):
    groups = {}
    names = {r['docs'][0].split('/')[0]: r['model'] + ' · ' + r['hardware'] for r in REPORTS}
    names.update(benchmark='通用测试方法', reference='参考资料')
    for path in sources:
        rel = path.relative_to(EVIDENCE)
        group = rel.parts[0] if len(rel.parts) > 1 else 'reference'
        groups.setdefault(group, []).append(f'<li><a href="{file_link(rel.as_posix())}">{e(markdown_title(path))}</a></li>')
    for path in sorted(EVIDENCE.rglob('*')):
        if path.suffix not in {'.json', '.yaml', '.csv', '.txt'}:
            continue
        rel = path.relative_to(EVIDENCE)
        groups.setdefault(rel.parts[0], []).append(f'<li><a href="{file_link(rel.as_posix())}">{e("/".join(rel.parts[1:]))}</a></li>')
    sections = ''.join(f'<details class="panel archive-group" id="{e(key)}"><summary><strong>{e(names.get(key, key))}</strong> <span>{len(links)} 项</span></summary><ul class="doc-list">{"".join(links)}</ul></details>' for key, links in groups.items())
    save('archive.html', page('测试归档', '<h1>测试归档</h1><p class="muted">浏览报告、配置和测量数据。本机地址与账户已脱敏。</p>' + sections,
                              script='<script defer src="assets/archive.js"></script>'))


def main():
    for report in REPORTS:
        for path in report['docs'] + report['configs']:
            if not (EVIDENCE / path).is_file():
                raise FileNotFoundError(path)
        if not report['images']:
            render_card(report)
        render_report(report)
    for _, path, _ in IMAGES.values():
        if not (EVIDENCE / path).is_file():
            raise FileNotFoundError(path)
    sources = sorted(EVIDENCE.rglob('*.md'))
    for path in sources:
        render_source(path)
    render_archive(sources)
    render_home()
    gallery = original_tiles(IMAGES) + ''.join(fallback_tile(report) for report in REPORTS if not report['images'])
    save('gallery.html', page('性能图集', f'<div class="section-heading gallery-heading"><div><h1>性能图集</h1><p>原始性能 PNG 与按实测数据生成的 HTML 图。图中配置和测试条件以各自标注为准。</p></div><a class="subtle-link" href="archive.html">测试归档 →</a></div><div class="gallery">{gallery}</div>'))
    print(f'Built {len(REPORTS)} reports and {len(sources)} source documents')


if __name__ == '__main__':
    main()
