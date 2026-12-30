# 我坐过的飞机 · 网页乘机册

[打开乘机册](https://hky1999.github.io/StraitWings/) · [军机机库](https://hky1999.github.io/StraitWings/hangar.html?section=airshow) · [高崎起飞](https://hky1999.github.io/StraitWings/flight.html?aircraft=B-5487&start=departure) · [选择跨海航线](https://hky1999.github.io/StraitWings/flight.html?start=routes)

首页按注册号展示我坐过的 80 架飞机，覆盖 17 家航空公司和 17 个机型系列。点击飞机卡片查看三维模型，拖动或按方向键旋转，双击复位。可以直接驾驶选中的飞机从厦门高崎起飞，或在「跨海航线」选择翔安或金门。网页中的航线是游戏任务，不代表我的真实乘机行程。

乘机册和飞行首页顶部的 **军机机库** 都可直接打开 16 型军机。可输入 `歼20`、`歼35` 或样机编号，点击卡片预览或直接起飞。

![网页乘机册](previews/book-main.png)

[手机版预览](previews/book-390.png) · [游戏操作和航线说明](Browser.md) · [游戏机队](FLEET.md)

## 乘机记录的维护方式

[乘机册](../web/assets/logbook.json)只记录已确认坐过的注册号，第一条为默认展示机号。机型、航司、贴图和可动部件来自[游戏机库](../web/assets/fleet/catalog.json)。以后增加游戏新机时，只有在乘机册单独添加对应机号，它才会出现在这里。无需写入登机牌、原始照片、乘机日期或乘客信息。推送到公开仓库会让清单本身公开，即使没有发布 Pages。

## 生成可独立部署的静态网站

在仓库根目录用 Node.js 22.16 或更高版本执行以下命令，不需要安装前端依赖。

```sh
node --test tests/browser.mjs tests/browser_fleet.mjs tests/contacts.mjs tests/deformation.mjs tests/routes.mjs tests/airshow.mjs tests/pages.mjs
node tools/build_pages.mjs
```

发布目录为 `dist/StraitWings/`。运行 `python -m http.server 8080 --bind 127.0.0.1 --directory dist` 后访问 [本机项目页](http://127.0.0.1:8080/StraitWings/)。如有旧版本残留文件，构建会报出具体路径。先把旧产物移到备份目录再构建。浏览器通过 HTTP 加载模块、模型和纹理，双击 HTML 可能无法读取资源。

| 相对于部署目录的链接 | 内容 |
| --- | --- |
| `./` | 乘机册首页，可按机型、航司和机号筛选 |
| `./?show=B-2486` | 国航 747-8 的展示视图 |
| `logbook.html?show=A6-EOQ` | 阿联酋航空 A380 的展示视图 |
| `flight.html?aircraft=B-5487&start=departure` | 厦航 737-800 从高崎 05 跑道起飞 |
| `flight.html?aircraft=B-659K&start=approach` | 国航 C919 五边进近 |
| `flight.html?aircraft=B-1395&start=routes` | 国航 MAX 8 选择航线 |
| `hangar.html` | 民航机库 |
| `hangar.html?section=airshow` | 独立军机机库，机号不计入乘机册 |
| `hangar.html?section=airshow&query=J35` | 比较舰载歼-35 和歼-35A |
| `flight.html?aircraft=61223&start=departure` | 歼-20 起飞训练 |

旧的 `?aircraft=…` 和 `?start=…` 链接仍会进入游戏。所有可发布文件使用相对路径。WebGL 2 不可用时乘机册显示静态预览，驾驶功能需要支持 WebGL 2 的浏览器。网页只按需载入所选飞机的三维机体和涂装，飞行控制在浏览器内完成。公开站点没有桌面端的 JSBSim、NPU 预测或 Game2Player 服务，自动驾驶使用网页规则控制器。

## 发布范围与检查

本版包含 672 个文件，约 84 MiB。民航和[军机机库](AIRSHOW.md)按需加载 38 套三维网格。51 项网页测试覆盖 80 架民航和 16 型军机前往两个目的地的 192 次航线模拟。机型参数见 [handling.mjs](../web/handling.mjs)。

乘机册会在三维模型下载期间先展示所选飞机的缩略图。发布时每架飞机的涂装会打成独立的 JSON 文件，内含原始 WebP 图像，换机时按需加载。以 B-5487 为例，7 张贴图只需一次请求。原始图片作为旧版缓存和网络出错时的后备。桌面模式继续使用独立贴图。

此项目站点[公开可见](https://docs.github.com/en/pages/getting-started-with-github-pages/changing-the-visibility-of-your-github-pages-site)。原私有站点和本机模式独立运行。发布前核对素材的使用许可，保留地图署名和依赖许可。流量取决于换机次数和浏览器缓存，发布容量及带宽以 [GitHub Pages 限制](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits)为准。

## 接入个人主页

**独立项目站点**　[海峡之翼](https://hky1999.github.io/StraitWings/) 使用 GitHub Pages 项目路径，保留根路径供个人主页使用。参见 [GitHub Pages 站点类型](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages)。

1. 把改动合入 main。[部署工作流](../.github/workflows/pages.yml)将网站发布与普通代码推送分开。
2. 在仓库 Settings → Pages 将发布来源设为 GitHub Actions，参见 [GitHub 自定义发布工作流](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages)。
3. 在 Actions 里手动运行 **Publish public web game**，选择 main 并勾选公开发布。构建任务先运行测试，仅上传 `dist/StraitWings/`，不上传 EXE、原始照片或模型服务。
4. 从部署结果里的地址打开首页，搜索 B-1395，查看模型、进入航线再返回。再从机库筛选 B-32CU 和 B-32L6，核对翼上出口，试飞并刷新带机号的链接。检查模型缓存、模块 MIME 和手机端表现。
5. 需要回退时，使用 Git 的 revert 恢复上一版静态资源，再对 main 执行同一工作流。也可在 Settings → Pages 取消发布。

也可以通过 Git 显式发版。先将待发布的内容推送到 main 并核对远端，随后把远端 main 完整的提交号写入 `.github/pages-release.txt`，单独提交这次发版记录，提交标题以 `[publish-pages] ` 开头，再推送 main。工作流会核对记录中的提交号与此次推送前的远端 main 一致，并测试和发布新提交的内容。没有更新发版记录的常规推送不会启动此流程。

**已有个人网站**　也可以仅把静态包内容放到个人网站的 `StraitWings/` 目录，保留原来的首页，加一个入口即可。

```html
<a href="./StraitWings/">我坐过的飞机 · 海峡之翼</a>
```

地图使用 [OpenStreetMap](https://www.openstreetmap.org/copyright) 数据。保留飞行画面中的署名、地图数据中的许可说明和 [Three.js 许可](../web/vendor/LICENSE.txt)。云层背景为生成的场景素材，机体预览使用游戏渲染。下载方式和地图制作见[网页版文档](Browser.md)。
