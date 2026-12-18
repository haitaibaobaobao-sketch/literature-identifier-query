# 文献标识查询平台

一个基于 Flask 的学术文献元数据查询工具：输入关键词或 DOI，同时查询 CrossRef 与 OpenAlex 两个公开数据源，合并去重后展示论文的标题、作者、期刊、年份、摘要、引用次数和 DOI；支持 BibTeX 引用导出。

![首页](docs/screenshots/s01_homepage.png)

## 功能

- **关键词搜索**：查询 CrossRef 与 OpenAlex，两个数据源结果去重、排序、字段合并
- **排序与分页**：按相关性 / 年份 / 引用次数排序，分页浏览
- **DOI 精确查询**：输入 DOI 直接查单篇文献，自动去掉 URL 前缀等写法
- **BibTeX 引用**：通过 doi.org 获取 BibTeX，可一键复制
- **DOI 验证**：检查 DOI 格式并确认是否有效
- **JSON 接口**：搜索、DOI 查询、BibTeX、验证四类接口
- **缓存与重试**：带过期时间的内存缓存；请求失败自动重试；单个数据源故障时自动使用另一个数据源的结果
- **不收集用户个人信息**：只展示公开的文献元数据，不下载论文全文

## 快速开始

需要 Python 3.10 及以上（3.8 以上一般也可以）。

```bash
pip install -r requirements.txt
python app.py
```

启动后在浏览器打开 http://127.0.0.1:5000 。

## 配置（环境变量）

所有配置都有默认值，在项目根目录新建 `.env` 或设置环境变量即可覆盖：

| 变量 | 默认值 | 说明 |
|---|---|---|
| `SECRET_KEY` | 内置默认值 | Flask 会话密钥，正式部署请改成自己的 |
| `DEBUG` | `True` | 调试模式，正式部署设为 `False` |
| `API_TIMEOUT` | `15` | 请求数据源超时（秒） |
| `API_RETRY_COUNT` | `2` | 请求失败重试次数 |
| `PER_PAGE` | `10` | 每页条数（上限 50） |
| `CACHE_ENABLED` | `True` | 是否开启内存缓存 |
| `CACHE_TTL` | `1800` | 缓存过期时间（秒） |
| `CACHE_MAX_SIZE` | `500` | 缓存条数上限 |
| `CROSSREF_MAILTO` | 空 | CrossRef 联系邮箱（可留空） |
| `OPENALEX_MAILTO` | 空 | OpenAlex 联系邮箱（可留空） |

## JSON 接口

| 接口 | 说明 |
|---|---|
| `GET /api/search?q=关键词&page=1&per_page=10&sort=relevance&source=all` | 搜索文献（`sort`：`relevance` / `year` / `year_asc` / `citations`；`source`：`all` / `crossref` / `openalex`） |
| `GET /api/doi/<doi>` | 按 DOI 查询单篇文献 |
| `GET /api/bibtex/<doi>` | 获取 BibTeX 引用 |
| `GET /api/verify/<doi>` | 验证 DOI 是否有效 |

## 页面

| 路径 | 说明 |
|---|---|
| `/` | 首页与搜索结果 |
| `/search?q=...` | 关键词搜索 |
| `/doi/<doi>` | 按 DOI 查看文献详情 |

## 目录结构

```
app.py              应用入口（Flask 应用工厂）
config.py           配置（环境变量 + 默认值）
routes/
  site.py           页面路由
  rest.py           JSON 接口
services/
  aggregator.py     多源结果编排（去重、排序、合并）
  crossref.py       CrossRef 数据源适配
  openalex.py       OpenAlex 数据源适配
  doi_org.py        doi.org 数据源适配
  merge.py          结果合并
  source.py         数据源基类
  transport.py      请求层（超时、重试）
utils/
  cache.py          带过期时间的内存缓存
  doi_codec.py      DOI 规范化与校验
  records.py        文献记录整理
  text.py           文本处理
templates/          页面模板
static/             样式与脚本
docs/screenshots/   界面截图
```

## 说明

- 数据来源：CrossRef、OpenAlex、doi.org（均为公开数据接口），本工具只做查询与整合。
- 请不要把 `DEBUG=True` 的实例直接暴露在公网。
- 本项目采用 MIT 许可证，详见 [LICENSE](LICENSE)。
