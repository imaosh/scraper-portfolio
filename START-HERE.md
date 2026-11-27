# 从这里开始（给你自己的操作手册，推完 GitHub 可以删掉）

## 包里有什么

```
scraper-portfolio/
├── README.md                        ← 放 GitHub 首页，客户第一眼看这个
├── LICENSE                          ← MIT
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

## 已经填好的部分

| 项目 | 值 |
|---|---|
| GitHub 用户名 | `imaosh` |
| 仓库地址 | `https://github.com/imaosh/scraper-portfolio` |
| 联系方式（README 内） | 微信 `zwzyzndsgkl` |
| 作者署名 | `imaosh` |
| 许可证 | MIT，版权人 `imaosh` |

所有 `<your-email>` / `<YOUR GITHUB LINK>` 这类占位符都换成了上面的真实值，
本地 git 也已经 init 并提交了 3 次。

---

## 剩下一步：把公钥加到 GitHub

手机已经生成了一把专用 SSH 密钥，公钥是这一串（一行，别换行、别加空格）：

```
ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIHpUSYI3e9+IzGHzugzLGwWYOOjvENOTyBrkKLNkvrQt scraper-portfolio@phone
```

加到 GitHub：

1. 手机浏览器打开 `https://github.com/settings/ssh/new`
   （没登录先登录，账号 `imaosh`）
2. **Title** 随便填，比如 `phone-proxmox`
3. **Key type** 保持 `Authentication Key`
4. **Key** 粘贴上面那一整行
5. 点 **Add SSH key**，可能要输一次密码

加完回来说一声，一条命令就能推上去。

---

## 如果不想弄 SSH

用浏览器手动上传也行，5 分钟：

1. `https://github.com/new` → 名字填 `scraper-portfolio` → **Public** →
   不要勾 "Add a README file" → Create
2. 进仓库点 `uploading an existing file`
3. 把 `scraper-portfolio` 文件夹里的**内容**拖进去（是里面那层，不是最外层）
4. Commit changes

手机上传文件夹麻烦的话，按这个顺序一个个来：
先传 `README.md`、`LICENSE`、`requirements.txt`，
再进 `project_a_catalog_scraper` 目录建同名目录传 `scraper.py`，
`project_b_js_render` 同理，最后传 `samples/` 和 `posts/`。

`.gitignore` 是隐藏文件，网页可能选不中，手动新建同名文件粘贴内容即可。

---

## 推上去之后

仓库页右上角 About 栏建议填：

- **Description**：
  `Runnable Python web scraping samples: pagination, retries, resumable crawls, API-vs-browser benchmark`
- **Topics**：
  `python` `web-scraping` `playwright` `beautifulsoup` `data-extraction` `automation`

然后把 `samples/catalog_sample.xlsx` 打开截一张图存手机相册——
发帖和报价时甩这张图，比说十句管用。

---

## 发帖顺序（重要）

**先有仓库，再发帖。** 顺序反了，第一批看到的人点进去是空的，白浪费曝光。

| 时间 | 动作 |
|---|---|
| 今天 | 推 GitHub，补 About/Topics，截图 xlsx |
| 今天 | 发 V2EX（中文，反馈快，能验证标题有没有吸引力） |
| 第 2 天 | 发掘金，同步到知乎 |
| 第 2-3 天 | 发 r/forhire（英文，7 天内同内容只能发一次） |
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
