# Python 网页数据采集 —— 可直接运行的示例

两个能 clone 下来两分钟跑通的采集项目。不是 notebook 演示：
重试、限速、编码、断点续爬都做了，跑完直接出客户能打开的表格。

[English README](README.md)

**这份仓库能证明什么**

| 能力 | 位置 |
|---|---|
| 跟着「下一页」分页，不猜 URL | `project_a_catalog_scraper/` |
| 进详情页补全只有详情页才有的字段 | `project_a_catalog_scraper/` |
| 指数退避重试 + UA 轮换 | 两个项目 |
| 断点续爬（JSON 检查点） | `project_a_catalog_scraper/` |
| 正确处理站点没声明 charset 的编码坑 | `project_a_catalog_scraper/` |
| 导出 CSV / JSON / 带格式的 Excel | 两个项目 |
| 无头浏览器处理客户端渲染页面 | `project_b_js_render/` |
| 成本判断：先探 JSON 接口，再决定要不要开浏览器 | `project_b_js_render/` |

---

## 项目 A —— 全站目录采集

**目标站**：`books.toscrape.com`（公开的爬虫练习站）

逐页翻目录，进每个商品详情页，把列表页数据和详情页独有字段合并成一张平表。

**每条记录 11 个字段**

`title`、`price_gbp`、`availability`、`rating`、`category`、`upc`、`reviews`、
`description`、`product_url`、`image_url`、`scraped_at`

**运行**

```bash
cd project_a_catalog_scraper
python3 scraper.py --pages 3              # 60 条，出 csv + json + xlsx
python3 scraper.py --pages 0 --delay 0.3  # 全站 1000 条
```

**工程细节**

- **分页** —— 每轮读 `li.next a`，不假设 `page-{n}.html`。站点换 URL 规则也不会废。
- **限速** —— `--delay` 强制两次请求之间的最小间隔，默认 0.4 秒，单进程压在 1 QPS 以内。
- **重试** —— `urllib3.Retry` 管连接和读取，429 / 5xx 走退避。实测跑 60 条时真的断过一次，日志里能看到自动恢复。
- **编码** —— 目标站 header 不写 charset，requests 会兜底成 ISO-8859-1，`£` 变成 `Â£`。客户端钉死 UTF-8。
- **断点续爬** —— 每完成一个商品 URL 就写进 `state/seen.json`，重跑自动跳过。1000 条跑到 800 崩了，只损失一页。
- **Excel** —— 列宽设好，首行冻结，客户打开不用动任何一格。

---

## 项目 B —— 混合采集（接口优先，浏览器兜底）

**目标站**：`quotes.toscrape.com`

页面看着像 JS 渲染，很多人的第一反应是上 Selenium。但通常它只是在调一个
JSON 接口，普通 HTTP 客户端直接打就行——便宜得多，也快得多。
这个项目不靠猜，直接量出来。

```bash
cd project_b_js_render
python3 scraper.py --mode bench      # 两条路径都跑，打印对比
python3 scraper.py --mode auto       # 先试接口，失败降级到浏览器
```

**实测结果**（3 页 30 条，单线程，普通机器）

| 方式 | 条数 | 耗时 | 速率 |
|---|---|---|---|
| JSON 接口 | 30 | 2.71 s | 11.1 条/秒 |
| 无头浏览器 | 30 | 11.02 s | 2.7 条/秒 |

同样的数据，**浏览器慢 4.1 倍**，而且差距随数据量线性放大。
1 万条的任务，就是 1 小时和 4 小时的区别。

浏览器那条路径也写正规了——等 `div.quote` 出现，不是 `sleep(5)`，
慢网络下不会偶发失败。它留给真正需要它的站点。

---

## 快速开始

```bash
git clone <本仓库>
cd scraper-portfolio
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium        # 只有项目 B 的浏览器模式需要
```

Python 3.10+，已在 3.12 测试。

---

## 接什么活

- **一次性采集** —— 给我一个站和字段清单，交付 Excel / CSV
- **定时监控** —— 每天/每周抓价格、库存、新上架，推到微信、邮件或飞书
- **接口逆向** —— 没有干净接口、有签名参数的站点
- **数据清洗** —— 去重、规范化、校验，客户真正付钱的那部分
- **可复用的管道** —— 交付你能自己跑的代码

**联系**：[开一个 issue](../../issues/new/choose)，写清目标站点和需要的字段，
我会回复可行性、工期和报价。

---

## 说明

两个目标站都是为了爬虫练习而公开的站点。采集器默认用克制的请求频率，
指向其他站点时请取得对方许可并遵守其条款。

只做公开数据的采集与整理。

MIT 协议。
