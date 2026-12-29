# 网页版在 GitHub Pages 上的部署评估

**适合发布公开试玩版。** 本仓库是公开仓库，Pages 项目站点的预计路径为 `https://hky1999.github.io/StraitWings/`，机库为同目录的 `hangar.html`。这是候选地址。本轮没有启用 Pages、触发部署或改变原有 ChatGPT Sites 站点的访问范围。

## 可以交付什么

- 仅发布 `web/`。本版共 561 个文件，72,734,578 字节，约 69.4 MiB。首页、80 个民航机号、16 型军机、按需加载的 38 份网格、手动驾驶和两条示范航线均可静态托管。机型参数取自 `web/handling.mjs`。
- 在本机将静态根目录挂在 `/StraitWings/` 后，通过 HTTP 逐个请求文件，核对了内容和模块 MIME。页面使用相对链接，机体和纹理相对 `import.meta.url` 解析。另跑过 45 项 Node 测试。实际 CDN 的缓存、模块 MIME 和用户浏览器渲染仍需在首次发布后检查。
- [GitHub Pages 的限制](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits)包括站点最大 1 GB 和每月 100 GB 软带宽上限。每人若完整下载站点一次，约 1,375 次即可接近该带宽。正常游戏只加载所选机型的资源，实际访问量取决于缓存与换机频率。
- [Pages 的可见性说明](https://docs.github.com/en/pages/getting-started-with-github-pages/changing-the-visibility-of-your-github-pages-site)解释了受限发布的适用条件。在这个公开仓库发布将提供公开访问。保留个人访问权限时继续使用原私有站点或游戏内的 **厦门航线**。
- Pages 无法运行 Python 服务、桌面 JSBSim、OpenVINO 或本机模型。远程站点使用浏览器端规则控制器，`/pilot/` 仅用于 127.0.0.1 本机模式。公开发布前需复核涂装和素材的使用许可，保留地图数据、署名、下载入口及依赖许可。

## 决定公开后如何发布

1. 在 Settings → Pages 中选择 GitHub Actions 来源。参见 [GitHub 官方自定义工作流](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages)。
2. 在 Actions 中手动选择 [Publish public web game](../.github/workflows/pages.yml)，分支选 main，勾选公开发布。工作流先执行浏览器测试，只打包 `web/`，再交给 github-pages 环境。普通 push 不会发布。
3. 打开该次任务返回的实际地址。按 L 进入机库，筛选 B-32CU 和 B-32L6 检查翼上出口，分别试飞。刷新带有机号参数的链接，确认没有 404 或脚本 MIME 报错。若机体缓存陈旧，重新加载页面并检查模型与目录是否同版。
4. 回退时可用 Git 的 revert 恢复上一版静态资源，再对 main 执行同一工作流。可在 Settings → Pages 取消站点发布。
