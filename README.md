# 专题研究 · 公开数据看板

不需要 API 密钥，不使用访问者个人数据，也不连接私人工作空间。基于独立的公开数据目录构建，未接入的指标只提供原始来源入口。

## GitHub Pages

1. 在新的公开 GitHub 仓库中保留 `docs/`、`scripts/`、`tests/` 和 `.github/workflows/pages.yml`，默认分支设为 `main`。
2. 在 **Settings → Pages → Build and deployment → Source** 选 **GitHub Actions**。
3. 在 **Actions → Build and refresh public dashboard → Run workflow** 手动运行一次。绿色完成后可在 **Settings → Pages → Visit site** 打开结果。不要求启用其他第三方 GitHub App。定时运行默认周一、周四 10:23 北京时间，GitHub 可能延迟或暂停长期不活跃仓库的定时任务。查看 Actions 运行记录确认最后更新时间。
4. 如果只想先上线静态快照，在 **Settings → Pages** 改选 **Deploy from a branch → main → /docs** 并保存。该方式不会启用定时刷新，也可手工运行本地拉数后更新仓库中的快照。

## 数据

- 美联储理事会 H.10：纽约中午美元兑人民币历史观测。原始数据正文及[复用说明](https://www.federalreserve.gov/disclaimer.htm)。不当成中间价或在岸收盘。
- 美国财政部：10 年期名义与实际平价收益率，各自读取原表 10 年期列，核对官方发布清单中的文件大小与 SHA-256。方法见[财政部利率统计](https://home.treasury.gov/policy-issues/financing-the-government/interest-rate-statistics/)。
- 序列从 2021 年起，缺失不补。图表短期显示最近 60 个原始观测，较长跨度按月取最后可用观测；CSV 始终是筛选范围内的全部原始观测。最新观测日期不等于发布日期。数据修订后可能变化，不适合作为无前视偏差的实时历史快照。
- 当前只同步以上三条；其余为原站入口。链接不代表数据可转载。新增序列前须单独确认复用条件。
- 定时任务无法完整核验来源时会停止本次部署，继续保留此前网页，不把空值发布成零。

## 本地核验

`python3 tests/check.py`、`node tests/check_ui.cjs`。用 `python3 scripts/refresh.py` 拉取最新公开数据；初始快照已随包附上。
