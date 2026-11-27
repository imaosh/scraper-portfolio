# 从这里开始（给你自己的操作手册，推完 GitHub 可以删掉）

## 包里有什么

```
scraper-portfolio/
├── README.md                        ← 放 GitHub 首页，客户第一眼看这个
├── requirements.txt
├── .gitignore
├── project_a_catalog_scraper/
│   └── scraper.py                   ← 全站抓取：分页+详情+断点续爬+三格式导出
├── project_b_js_render/
│   └── scraper.py                   ← 接口优先+浏览器兜底+性能对比
├── samples/
│   ├── catalog_sample.xlsx          ← 真跑出来的 60 条 11 字段，零空值
│   ├── catalog_sample.csv
│   ├── bench_api.csv
│   └── bench_browser.csv
└── posts/
    ├── juejin.md                    ← 掘金/知乎发帖稿
    ├── reddit-forhire.md            ← r/forhire 发帖稿（英文）
    └── v2ex.md                      ← V2EX 发帖稿
```

代码已经实际跑通过，不是纸上示范：

- 项目 A：60 条记录，11 个字段全部非空，25 个分类，价格 £12.84–£57.31，
  63 次请求，中途真的遇到一次连接中断并被重试救回来
- 项目 B：接口 2.71s / 浏览器 11.02s，差 4.1 倍

---

## 推之前必须改三处

1. **README.md 结尾的联系方式**
   搜 `<your-email>` 和 `<your-upwork-or-site>`，换成你真实的。
   不想公开邮箱就只留 GitHub Issues 或一个表单页。

2. **posts/reddit-forhire.md 和 posts/v2ex.md 里的链接**
   把 `<YOUR GITHUB LINK>` 换成真实仓库地址。

3. **两个 scraper.py 顶部的 `Author: <your name>`**
   换成你的名字或 GitHub ID。

---

## 推到 GitHub

### 方式一：手机浏览器上传（最快，5 分钟）

1. GitHub 网页 → New repository → 名字建议 `scraper-portfolio` → **Public**（私有仓库别人看不到，等于没做）→ 不要勾 README
2. 创建后点 `uploading an existing file`
3. 把 `scraper-portfolio` 文件夹里的**内容**拖进去（注意：要上传里面的文件和文件夹，不要上传最外层那一层）
   - 手机上不好拖文件夹的话，就一个一个来：先传 `README.md`、`requirements.txt`、`.gitignore`，再进 `project_a_catalog_scraper` 目录建同名目录传 `scraper.py`
4. Commit

`.gitignore` 是隐藏文件，网页上传可能选不中。传不上去不影响运行，
但建议手动新建一个同名文件粘贴内容。

### 方式二：电脑上 git push（推荐，干净）

在电脑上：

```bash
# 把 zip 解压到电脑，进入目录
cd scraper-portfolio

# 仓库已经 init 并 commit 过了，只需接上远端
git remote add origin https://github.com/<你的用户名>/scraper-portfolio.git
git branch -M main
git push -u origin main
```

推上去之后，GitHub 仓库页右上角 About 栏建议填：

- Description: `Runnable Python web scraping samples: pagination, retries, resumable crawls, API-vs-browser benchmark`
- Topics: `python` `web-scraping` `playwright` `beautifulsoup` `data-extraction` `scrapy` `automation`

---

## 发帖顺序（重要）

**先有仓库，再发帖。** 顺序反了，第一批看到的人点进去是空的，白浪费曝光。

推荐节奏：

| 时间 | 动作 |
|---|---|
| 今天 | 推 GitHub，补 About/Topics，把 samples 里的 xlsx 截图存一张 |
| 今天 | 发 V2EX（中文，反馈快，能验证标题有没有吸引力） |
| 第 2 天 | 发掘金，同步到知乎 |
| 第 2-3 天 | 发 r/forhire（英文，注意 7 天内同内容只能发一次） |
| 持续 | 每接到一个问题就写成一篇文章，反哺流量 |

---

## 有人来问的时候怎么接

**报价前必做**：让他把目标站 URL 和字段清单发过来，你自己跑 10 条试一下。
能跑通再报价，跑不通就直说做不到——比你收了定金做不出来强一百倍。

**报价公式**：`预估工时 × 时薪 × 1.3`（那 30% 是改版维护和沟通成本）

**首次合作的报价参考**

| 需求 | 报价 |
|---|---|
| 单页静态、字段少 | $30–80 |
| 带分页 / 详情页 | $80–250 |
| 有反爬 / 需要登录 | $250–800 |
| 定时监控（每月） | $50–200/月 |

**收款**：海外走 Upwork 或 Wise，国内直接转账。定金 30–50%，别做完了再收。

---

## 一条底线

只做公开数据的采集与整理。个人隐私、通讯录、身份证、需要登录才能看到的
他人数据，一律不接——这类单子单价再高，出事就是全责，且不可逆。
