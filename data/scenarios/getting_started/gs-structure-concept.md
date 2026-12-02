# 理解四层结构概念（Project-Board-List-Card）
by: case_designer, case_prospector
功能点编码: gs-structure-concept

## 关联功能
- 编码: gs-structure-concept
- 模块: Getting Started
- 依赖前置功能点: 无

## 前置条件
- 已成功注册并登录 4ga Boards
- 系统自动创建入门 Project 与 Board
用户已登录系统或访问文档结构说明部分。

## 用例列表

### 阅读文档理解四层结构定义 [正向]
步骤:
1. 打开 docs/Getting_Started/intro.md 并定位至 Structure 章节
2. 阅读 Project、Board、List、Card 的定义
3. 理解各级之间的包含关系

预期:
1. 页面清晰展示四层结构及其层级关系
2. Project 位于最顶层，Board 在 Project 内，List 在 Board 内，Card 在 List 内
3. 各层的职责定义明确无歧义

### 通过应用实际界面观察层级 [替代]
步骤:
1. 登录 4ga Boards
2. 在侧边栏或项目导航中浏览各级元素
3. 进入看板查看列表和卡片

预期:
1. 实例中存在项目容器
2. 项目内包含一个或多个看板
3. 看板内包含多个列表列
4. 列表内包含可移动的卡片

### 查看包含子任务的卡片层级 [边界]
步骤:
1. 打开一张包含子任务的卡片
2. 查看 Card 与 Subtask 的关系

预期:
1. 文档中提到 Card 可包含 optional subtasks，卡片详情中应能查看和管理子任务
2. 层级关系清晰：Card ＞ Subtask

### 文档缺少某一层级的定义 [负向]
步骤:
1. 检查文档 Structure 章节是否包含全部四层定义

预期:
1. 若缺少 Project、Board、List 或 Card 中任意一层的定义，文档存在结构性缺失
2. 用户无法完整理解产品架构

### 层级关系描述与实际界面不符 [负向]
步骤:
1. 对比文档描述的 Project ＞ Board ＞ List ＞ Card 层级与实际应用导航层级

预期:
1. 若实际界面中无法识别四层或存在额外层级，文档描述与实际产品不符
2. 可能导致用户理解偏差

### 列表中无卡片时的空状态 [负向]
步骤:
1. 创建一个空列表（无卡片）
2. 观察空列表的展示和操作体验

预期:
1. 空列表应清晰显示为空状态或允许添加新卡片
2. 四层结构中 List 的"空"场景应被系统妥善处理

### 浏览入门看板直观理解四层结构 [正向]
步骤:
1. 注册登录后进入 Dashboard，观察左侧 Sidebar
2. 在 Sidebar 中展开 "Getting started" Project，看到其下的 "Learn 4ga Boards" Board
3. 点击 Board 名称进入看板视图
4. 在看板中横向浏览各个 List（列）及其下的 Card
5. 点击某张 Card 查看详情

预期:
1. Sidebar 中 Project 作为顶层容器，右侧箭头可展开/折叠其包含的 Board
2. Board 作为工作区，内部以横向滚动的 List 列形式组织
3. List 代表工作流阶段（如 Getting Started、Basics、Cards、Done），每列顶部显示列名与 Card 数量
4. Card 代表具体任务，可在列内上下拖动排序，也可跨列移动
5. 点击 Card 后弹出 Card 详情面板，展示描述、评论、标签、成员、截止日期、附件等字段

### 通过 "Basics" List 中的 Card 学习结构操作 [替代]
步骤:
1. 在 "Learn 4ga Boards" Board 中找到 "Basics" List
2. 依次点击 "Projects/boards filtering"、"Navigating across the board"、"Board menu (filtering, members)" Card
3. 阅读 Card 内的描述说明

预期:
1. "Projects/boards filtering" Card 说明如何在 Sidebar 中筛选 Project 与 Board
2. "Navigating across the board" Card 说明看板内的导航方式
3. "Board menu (filtering, members)" Card 说明 Board 顶部菜单栏的功能（筛选、成员管理）
4. 所有 Card 均带有描述图标，表示包含详细文字说明

### 切换 Board View 与 List View [替代]
步骤:
1. 进入任意 Board（如 "Learn 4ga Boards"）
2. 点击看板顶部工具栏的 "Switch to List View" 按钮
3. 再次点击 "Switch to Board View" 按钮

预期:
1. 默认视图为 Board View（横向 List 列）
2. 点击 Switch to List View 后，界面变为纵向列表形式，每个 List 纵向堆叠显示其 Card
3. 点击 Switch to Board View 后，界面恢复为横向 Kanban 列视图
4. 视图切换平滑，Card 内容与顺序保持一致

### 操作 Collapse/Expand List [边界]
步骤:
1. 在看板中找到一个展开的 List（如 "Getting Started"）
2. 点击该 List 顶部的 "Collapse List" 按钮
3. 点击已折叠 List 的 "Expand List" 按钮

预期:
1. 折叠后 List 仅保留标题行与 Card 数量，Card 内容被隐藏
2. 展开后 List 恢复完整显示，Card 全部可见
3. 入门看板中专门放置了 "Empty collapsed list"（0 cards）与 "Collapsed list"（1 card）作为折叠状态示例

### 从 Board 层级返回 Project 层级 [边界]
步骤:
1. 在看板视图中，点击顶部工具栏的 "Back to Project" 按钮

预期:
1. 页面返回 Project 层级视图或 Dashboard
2. 用户可在此视图下看到该 Project 下的所有 Board 列表

## 来源依据
- `docs/Getting_Started/intro.md#Structure`: "4ga Boards is using a four-level structure to help you maintain even the most complicated projects:"
- `docs/Getting_Started/intro.md#Structure`: "Project is a highest level of organization in 4ga Boards, a container holding boards."
- `docs/Getting_Started/intro.md#Structure`: "Board is a workspace within a project where tasks are organized through lists."
- `docs/Getting_Started/intro.md#Structure`: "List is a column on the board representing different stages or categories of the workflow (e.g. "To Do", "Doing"), with tasks attached to it."
- `docs/Getting_Started/intro.md#Structure`: "Card is representing individual task (with optional subtasks) that can be moved across lists."
- `依据通用经验`: 层级关系不符、空列表状态、文档内容缺失属于通用文档与产品一致性异常
- `docs/Getting_Started/intro.md#Structure`: "[Project](./project) is a highest level of organization in 4ga Boards, a container holding boards."
- `docs/Getting_Started/intro.md#Structure`: "[Board](./board) is a workspace within a project where tasks are organized through lists."
- `docs/Getting_Started/intro.md#Structure`: "[List](./list) is a column on the board representing different stages or categories of the workflow (e.g. \"To Do\", \"Doing\"), with tasks attached to it."
- `docs/Getting_Started/intro.md#Structure`: "[Card](./card) is representing individual task (with optional subtasks) that can be moved across lists."
- `依据实测观察`: 入门看板 "Learn 4ga Boards" 展示 Project（Getting started）→ Board（Learn 4ga Boards）→ List（Getting Started / Basics / Cards / Done 等）→ Card（31 张）四层结构；提供 Board View / List View 切换按钮；提供 Collapse/Expand List 交互；"Basics" List 中的 Card 直接 teach 用户结构使用方法
- `依据通用经验`: 视图切换与层级导航为典型边界场景

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 理解四层结构概念（Project-Board-List-Card）_正向 | getting_started | - 已成功注册并登录 4ga Boards - 系统自动创建入门 Project 与 Board 用户已登录系统或访问文档结构说明部分。 | 1. 打开 docs/Getting_Started/intro.md 并定位至 Structure 章节<br>2. 阅读 Project、Board、List、Card 的定义<br>3. 理解各级之间的包含关系<br>1. 登录 4ga Boards<br>2. 在侧边栏或项目导航中浏览各级元素<br>3. 进入看板查看列表和卡片<br>1. 注册登录后进入 Dashboard，观察左侧 Sidebar<br>2. 在 Sidebar 中展开 "Getting started" Project，看到其下的 "Learn 4ga Boards" Board<br>3. 点击 Board 名称进入看板视图<br>4. 在看板中横向浏览各个 List（列）及其下的 Card<br>5. 点击某张 Card 查看详情<br>1. 在 "Learn 4ga Boards" Board 中找到 "Basics" List<br>2. 依次点击 "Projects/boards filtering"、"Navigating across the board"、"Board menu (filtering, members)" Card<br>3. 阅读 Card 内的描述说明<br>1. 进入任意 Board（如 "Learn 4ga Boards"）<br>2. 点击看板顶部工具栏的 "Switch to List View" 按钮<br>3. 再次点击 "Switch to Board View" 按钮 | 1. 页面清晰展示四层结构及其层级关系<br>2. Project 位于最顶层，Board 在 Project 内，List 在 Board 内，Card 在 List 内<br>3. 各层的职责定义明确无歧义<br>1. 实例中存在项目容器<br>2. 项目内包含一个或多个看板<br>3. 看板内包含多个列表列<br>4. 列表内包含可移动的卡片<br>1. Sidebar 中 Project 作为顶层容器，右侧箭头可展开/折叠其包含的 Board<br>2. Board 作为工作区，内部以横向滚动的 List 列形式组织<br>3. List 代表工作流阶段（如 Getting Started、Basics、Cards、Done），每列顶部显示列名与 Card 数量<br>4. Card 代表具体任务，可在列内上下拖动排序，也可跨列移动<br>5. 点击 Card 后弹出 Card 详情面板，展示描述、评论、标签、成员、截止日期、附件等字段<br>1. "Projects/boards filtering" Card 说明如何在 Sidebar 中筛选 Project 与 Board<br>2. "Navigating across the board" Card 说明看板内的导航方式<br>3. "Board menu (filtering, members)" Card 说明 Board 顶部菜单栏的功能（筛选、成员管理）<br>4. 所有 Card 均带有描述图标，表示包含详细文字说明<br>1. 默认视图为 Board View（横向 List 列）<br>2. 点击 Switch to List View 后，界面变为纵向列表形式，每个 List 纵向堆叠显示其 Card<br>3. 点击 Switch to Board View 后，界面恢复为横向 Kanban 列视图<br>4. 视图切换平滑，Card 内容与顺序保持一致 | `docs/Getting_Started/intro.md#Structure`: "4ga Boards is using a four-level structure to help you maintain even the most complicated projects:"<br>`docs/Getting_Started/intro.md#Structure`: "Project is a highest level of organization in 4ga Boards, a container holding boards."<br>`docs/Getting_Started/intro.md#Structure`: "Board is a workspace within a project where tasks are organized through lists."<br>`docs/Getting_Started/intro.md#Structure`: "List is a column on the board representing different stages or categories of the workflow (e.g. "To Do", "Doing"), with tasks attached to it."<br>`docs/Getting_Started/intro.md#Structure`: "Card is representing individual task (with optional subtasks) that can be moved across lists."<br>`docs/Getting_Started/intro.md#Structure`: "[Project](./project) is a highest level of organization in 4ga Boards, a container holding boards."<br>`docs/Getting_Started/intro.md#Structure`: "[Board](./board) is a workspace within a project where tasks are organized through lists."<br>`docs/Getting_Started/intro.md#Structure`: "[List](./list) is a column on the board representing different stages or categories of the workflow (e.g. \"To Do\", \"Doing\"), with tasks attached to it."<br>`docs/Getting_Started/intro.md#Structure`: "[Card](./card) is representing individual task (with optional subtasks) that can be moved across lists."<br>`依据通用经验`: 层级关系不符、空列表状态、文档内容缺失属于通用文档与产品一致性异常<br>`依据通用经验`: 视图切换与层级导航为典型边界场景 |
| 理解四层结构概念（Project-Board-List-Card）_反向 | getting_started | - 已成功注册并登录 4ga Boards - 系统自动创建入门 Project 与 Board 用户已登录系统或访问文档结构说明部分。 | 1. 打开一张包含子任务的卡片<br>2. 查看 Card 与 Subtask 的关系<br>1. 检查文档 Structure 章节是否包含全部四层定义<br>1. 对比文档描述的 Project ＞ Board ＞ List ＞ Card 层级与实际应用导航层级<br>1. 创建一个空列表（无卡片）<br>2. 观察空列表的展示和操作体验<br>1. 在看板中找到一个展开的 List（如 "Getting Started"）<br>2. 点击该 List 顶部的 "Collapse List" 按钮<br>3. 点击已折叠 List 的 "Expand List" 按钮<br>1. 在看板视图中，点击顶部工具栏的 "Back to Project" 按钮 | 1. 文档中提到 Card 可包含 optional subtasks，卡片详情中应能查看和管理子任务<br>2. 层级关系清晰：Card ＞ Subtask<br>1. 若缺少 Project、Board、List 或 Card 中任意一层的定义，文档存在结构性缺失<br>2. 用户无法完整理解产品架构<br>1. 若实际界面中无法识别四层或存在额外层级，文档描述与实际产品不符<br>2. 可能导致用户理解偏差<br>1. 空列表应清晰显示为空状态或允许添加新卡片<br>2. 四层结构中 List 的"空"场景应被系统妥善处理<br>1. 折叠后 List 仅保留标题行与 Card 数量，Card 内容被隐藏<br>2. 展开后 List 恢复完整显示，Card 全部可见<br>3. 入门看板中专门放置了 "Empty collapsed list"（0 cards）与 "Collapsed list"（1 card）作为折叠状态示例<br>1. 页面返回 Project 层级视图或 Dashboard<br>2. 用户可在此视图下看到该 Project 下的所有 Board 列表 | `docs/Getting_Started/intro.md#Structure`: "4ga Boards is using a four-level structure to help you maintain even the most complicated projects:"<br>`docs/Getting_Started/intro.md#Structure`: "Project is a highest level of organization in 4ga Boards, a container holding boards."<br>`docs/Getting_Started/intro.md#Structure`: "Board is a workspace within a project where tasks are organized through lists."<br>`docs/Getting_Started/intro.md#Structure`: "List is a column on the board representing different stages or categories of the workflow (e.g. "To Do", "Doing"), with tasks attached to it."<br>`docs/Getting_Started/intro.md#Structure`: "Card is representing individual task (with optional subtasks) that can be moved across lists."<br>`docs/Getting_Started/intro.md#Structure`: "[Project](./project) is a highest level of organization in 4ga Boards, a container holding boards."<br>`docs/Getting_Started/intro.md#Structure`: "[Board](./board) is a workspace within a project where tasks are organized through lists."<br>`docs/Getting_Started/intro.md#Structure`: "[List](./list) is a column on the board representing different stages or categories of the workflow (e.g. \"To Do\", \"Doing\"), with tasks attached to it."<br>`docs/Getting_Started/intro.md#Structure`: "[Card](./card) is representing individual task (with optional subtasks) that can be moved across lists."<br>`依据通用经验`: 层级关系不符、空列表状态、文档内容缺失属于通用文档与产品一致性异常<br>`依据通用经验`: 视图切换与层级导航为典型边界场景 |
