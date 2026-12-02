# 了解 4ga Boards 是什么
by: case_designer, case_prospector
功能点编码: gs-intro

## 关联功能
- 编码: gs-intro
- 模块: Getting Started
- 依赖前置功能点: 无

## 前置条件
- 已成功注册并登录 4ga Boards
- 系统自动创建入门 Project 与 Board（isImportedBoard=true）
用户可访问 4ga Boards 文档页面或应用已部署可访问。

## 用例列表

### 阅读文档完整产品介绍 [正向]
步骤:
1. 打开 docs/Getting_Started/intro.md
2. 定位至 "What exactly is 4ga Boards?" 章节
3. 阅读 4ga Boards 的定义、看板概念说明及主视图截图

预期:
1. 页面显示 4ga Boards 的定义："a convienient and easy to grasp management tool based on the kanban board technique"
2. 页面展示主视图截图，直观呈现看板界面
3. 看板技术概念解释清晰：以卡片形式展示任务，跨列移动代表不同流程阶段

### 通过应用主界面直观认识 [替代]
步骤:
1. 登录 4ga Boards 应用
2. 查看默认首页或引导看板

预期:
1. 首页直接展示看板视图，包含卡片和代表不同阶段的列
2. 界面直观体现看板管理工具特征，与文档描述一致

### 仅阅读文字不看截图能否理解核心概念 [边界]
步骤:
1. 在弱网络或禁用图片加载的条件下访问 intro.md
2. 仅阅读 "What exactly is 4ga Boards?" 的文本内容

预期:
1. 纯文本足以说明 4ga Boards 是基于看板技术的管理工具
2. 核心定义不依赖图片即可传达

### 文档核心定义段落缺失 [负向]
步骤:
1. 检查 docs/Getting_Started/intro.md 中 "What exactly is 4ga Boards?" 章节完整性

预期:
1. 若核心定义段落缺失，文档存在结构性缺失
2. 用户无法从文档获取产品介绍信息

### 文档截图与当前实际版本严重不符 [负向]
步骤:
1. 对比文档中的主视图截图与当前版本实际应用首页

预期:
1. 若界面已更新但文档截图未同步，存在描述与实际不符的情况
2. 用户可能产生认知偏差

### 文档中关键外部链接失效 [负向]
步骤:
1. 检查文档中的链接（如 demo instance、contact us、GitHub 等）是否可访问

预期:
1. 若关键链接（如 https://demo.4gaboards.com/）失效，用户无法通过文档引导进一步体验产品
2. 文档可用性受损

### 注册后浏览自动创建的入门看板 [正向]
步骤:
1. 使用有效邮箱完成注册，系统自动登录并进入 Dashboard
2. 在 Dashboard 侧边栏观察自动创建的 Project 与 Board
3. 点击 "Learn 4ga Boards" Board 进入看板视图
4. 浏览各个 List 下的 Card

预期:
1. Dashboard 侧边栏显示 "Getting started" Project，其下包含 "Learn 4ga Boards" Board
2. 看板标题显示 "Learn 4ga Boards · Getting started"
3. 看板包含多个教学 List：Getting Started（4 cards）、Useful Links（4 cards）、Basics（5 cards）、Settings（3 cards）、Cards（9 cards）、Description/Comments Text editor（5 cards）、Done（0 cards）等
4. 总计 31 张 Card，每张 Card 均带有描述图标或附件/评论/标签/成员等标识

### 通过 "Useful Links" 卡片访问官方文档与网站 [替代]
步骤:
1. 在 "Learn 4ga Boards" Board 中，找到 "Useful Links" List
2. 点击 "4ga Boards Website" Card
3. 点击 "Documentation" Card
4. 点击 "GitHub" Card

预期:
1. 各 Card 内包含对应外部链接（https://4gaboards.com、文档站点、GitHub 仓库）
2. 点击后在新标签页打开对应网站
3. 链接均可用且内容匹配 Card 标题

### 在 "Getting Started" List 中查看语言与快捷键说明 [边界]
步骤:
1. 在 "Getting Started" List 中点击 "Different language of Getting Started?" Card
2. 点击 "Useful key combinations" Card
3. 点击 "Work efficiently" Card

预期:
1. "Different language of Getting Started?" Card 包含描述，说明如何切换界面语言
2. "Useful key combinations" Card 标注了 "Unique Feature" 标签，包含快捷键说明
3. "Work efficiently" Card 标注了 "Best Practices" 与 "Unique Feature" 标签，包含效率提升建议

### 未注册用户尝试直接访问入门看板 [负向]
步骤:
1. 在未登录状态下，直接访问已知的入门看板 URL（如 /boards/<board_id>）

预期:
1. 页面被重定向至登录页（https://demo.4gaboards.com/login）
2. 未登录用户无法查看任何 Board 内容
3. 服务端返回 401 或执行前端路由拦截

## 来源依据
- `docs/Getting_Started/intro.md#What exactly is 4ga Boards?`: "4ga Boards is a convienient and easy to grasp management tool based on the kanban board technique. A kanban board is a visual tool used to manage and optimize workflows, which displays tasks as cards across columns that can represent different stages of a process."
- `docs/Getting_Started/intro.md#What exactly is 4ga Boards?`: "The main view of 4ga Boards, which you will probably see for the most time can be seen below."
- `docs/Getting_Started/intro.md#Getting started`: "Hello! This guide aims to provide a comprehensive tutorial for you to get started with 4ga Boards."
- `依据通用经验`: 文档截图过期、关键链接失效、核心内容缺失属于通用文档质量异常
- `docs/Getting_Started/intro.md#What exactly is 4ga Boards?`: "![Main view showing the getting started board](/img/mainviewgettingstarted_en.png)"
- `依据实测观察`: 新用户注册后系统自动创建 "Getting started" Project 与 "Learn 4ga Boards" Board，内含 31 张教学 Card；看板 URL 为 /boards/1859351436815500482，isImportedBoard=true，createdById 与当前用户一致
- `依据通用经验`: 未授权访问为典型异常场景

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 了解 4ga Boards 是什么_正向 | getting_started | - 已成功注册并登录 4ga Boards - 系统自动创建入门 Project 与 Board（isImportedBoard=true） 用户可访问 4ga Boards 文档页面或应用已部署可访问。 | 1. 打开 docs/Getting_Started/intro.md<br>2. 定位至 "What exactly is 4ga Boards?" 章节<br>3. 阅读 4ga Boards 的定义、看板概念说明及主视图截图<br>1. 登录 4ga Boards 应用<br>2. 查看默认首页或引导看板<br>1. 使用有效邮箱完成注册，系统自动登录并进入 Dashboard<br>2. 在 Dashboard 侧边栏观察自动创建的 Project 与 Board<br>3. 点击 "Learn 4ga Boards" Board 进入看板视图<br>4. 浏览各个 List 下的 Card<br>1. 在 "Learn 4ga Boards" Board 中，找到 "Useful Links" List<br>2. 点击 "4ga Boards Website" Card<br>3. 点击 "Documentation" Card<br>4. 点击 "GitHub" Card | 1. 页面显示 4ga Boards 的定义："a convienient and easy to grasp management tool based on the kanban board technique"<br>2. 页面展示主视图截图，直观呈现看板界面<br>3. 看板技术概念解释清晰：以卡片形式展示任务，跨列移动代表不同流程阶段<br>1. 首页直接展示看板视图，包含卡片和代表不同阶段的列<br>2. 界面直观体现看板管理工具特征，与文档描述一致<br>1. Dashboard 侧边栏显示 "Getting started" Project，其下包含 "Learn 4ga Boards" Board<br>2. 看板标题显示 "Learn 4ga Boards · Getting started"<br>3. 看板包含多个教学 List：Getting Started（4 cards）、Useful Links（4 cards）、Basics（5 cards）、Settings（3 cards）、Cards（9 cards）、Description/Comments Text editor（5 cards）、Done（0 cards）等<br>4. 总计 31 张 Card，每张 Card 均带有描述图标或附件/评论/标签/成员等标识<br>1. 各 Card 内包含对应外部链接（https://4gaboards.com、文档站点、GitHub 仓库）<br>2. 点击后在新标签页打开对应网站<br>3. 链接均可用且内容匹配 Card 标题 | `docs/Getting_Started/intro.md#What exactly is 4ga Boards?`: "4ga Boards is a convienient and easy to grasp management tool based on the kanban board technique. A kanban board is a visual tool used to manage and optimize workflows, which displays tasks as cards across columns that can represent different stages of a process."<br>`docs/Getting_Started/intro.md#What exactly is 4ga Boards?`: "The main view of 4ga Boards, which you will probably see for the most time can be seen below."<br>`docs/Getting_Started/intro.md#Getting started`: "Hello! This guide aims to provide a comprehensive tutorial for you to get started with 4ga Boards."<br>`docs/Getting_Started/intro.md#What exactly is 4ga Boards?`: "![Main view showing the getting started board](/img/mainviewgettingstarted_en.png)"<br>`依据通用经验`: 文档截图过期、关键链接失效、核心内容缺失属于通用文档质量异常<br>`依据通用经验`: 未授权访问为典型异常场景 |
| 了解 4ga Boards 是什么_反向 | getting_started | - 已成功注册并登录 4ga Boards - 系统自动创建入门 Project 与 Board（isImportedBoard=true） 用户可访问 4ga Boards 文档页面或应用已部署可访问。 | 1. 在弱网络或禁用图片加载的条件下访问 intro.md<br>2. 仅阅读 "What exactly is 4ga Boards?" 的文本内容<br>1. 检查 docs/Getting_Started/intro.md 中 "What exactly is 4ga Boards?" 章节完整性<br>1. 对比文档中的主视图截图与当前版本实际应用首页<br>1. 检查文档中的链接（如 demo instance、contact us、GitHub 等）是否可访问<br>1. 在 "Getting Started" List 中点击 "Different language of Getting Started?" Card<br>2. 点击 "Useful key combinations" Card<br>3. 点击 "Work efficiently" Card<br>1. 在未登录状态下，直接访问已知的入门看板 URL（如 /boards/＜board_id＞） | 1. 纯文本足以说明 4ga Boards 是基于看板技术的管理工具<br>2. 核心定义不依赖图片即可传达<br>1. 若核心定义段落缺失，文档存在结构性缺失<br>2. 用户无法从文档获取产品介绍信息<br>1. 若界面已更新但文档截图未同步，存在描述与实际不符的情况<br>2. 用户可能产生认知偏差<br>1. 若关键链接（如 https://demo.4gaboards.com/）失效，用户无法通过文档引导进一步体验产品<br>2. 文档可用性受损<br>1. "Different language of Getting Started?" Card 包含描述，说明如何切换界面语言<br>2. "Useful key combinations" Card 标注了 "Unique Feature" 标签，包含快捷键说明<br>3. "Work efficiently" Card 标注了 "Best Practices" 与 "Unique Feature" 标签，包含效率提升建议<br>1. 页面被重定向至登录页（https://demo.4gaboards.com/login）<br>2. 未登录用户无法查看任何 Board 内容<br>3. 服务端返回 401 或执行前端路由拦截 | `docs/Getting_Started/intro.md#What exactly is 4ga Boards?`: "4ga Boards is a convienient and easy to grasp management tool based on the kanban board technique. A kanban board is a visual tool used to manage and optimize workflows, which displays tasks as cards across columns that can represent different stages of a process."<br>`docs/Getting_Started/intro.md#What exactly is 4ga Boards?`: "The main view of 4ga Boards, which you will probably see for the most time can be seen below."<br>`docs/Getting_Started/intro.md#Getting started`: "Hello! This guide aims to provide a comprehensive tutorial for you to get started with 4ga Boards."<br>`docs/Getting_Started/intro.md#What exactly is 4ga Boards?`: "![Main view showing the getting started board](/img/mainviewgettingstarted_en.png)"<br>`依据通用经验`: 文档截图过期、关键链接失效、核心内容缺失属于通用文档质量异常<br>`依据通用经验`: 未授权访问为典型异常场景 |
