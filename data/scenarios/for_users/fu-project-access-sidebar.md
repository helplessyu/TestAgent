# 从侧边栏查看项目
by: case_designer, case_prospector
功能点编码: fu-project-access-sidebar

## 关联功能
- 编码: fu-project-access-sidebar
- 模块: For Users
- 依赖前置功能点: fc-account-local-login

## 前置条件
用户已登录，侧边栏可见
用户已登录，侧边栏可见，且账户下存在至少一个可访问的项目。

## 用例列表

### 点击侧边栏项目名称导航 [正向]
步骤:
1. 在左侧侧边栏中，找到目标项目名称。
2. 点击该项目名称。

预期:
1. 页面跳转到该项目下的默认看板或看板列表。
2. 侧边栏中该项目名称高亮显示（蓝色）。

### 侧边栏中项目展开后查看看板 [替代]
步骤:
1. 在侧边栏中点击项目名称旁的三角形展开项目。
2. 点击该项目下的某个看板名称。

预期:
1. 页面跳转到该看板视图。
2. 侧边栏中选中的看板名称高亮显示。

### 侧边栏收起状态下查看项目 [边界]
步骤:
1. 将侧边栏隐藏（toggle off）。
2. 再次显示侧边栏并查看项目列表。

预期:
1. 侧边栏重新显示后，项目列表与隐藏前一致。

### 无项目权限时侧边栏显示 [负向]
步骤:
1. 以无任何项目权限的用户身份查看侧边栏。

预期:
1. 侧边栏中不显示项目列表，或提示空状态。

### 点击侧边栏中的项目名称 [正向]
步骤:
1. 在侧边栏中找到项目列表
2. 点击某个项目名称（如 "Getting started"）

预期:
1. 页面导航到该项目视图
2. 侧边栏保持可见

### 点击侧边栏中项目下的看板名称 [替代]
步骤:
1. 展开侧边栏中某个项目的看板列表
2. 点击看板名称（如 "Learn 4ga Boards"）

预期:
1. 页面直接导航到该看板视图

## 来源依据
- `docs/For_Users/project.md#Project`: "All of the projects can be accessed from the dashboard view (3) or using the sidebar (2)."
- `docs/For_Users/sidebar.md#Sidebar`: "You can quickly navigate between different projects/boards by clicking on their names. Selected project/board will be highlighted with blueish color."
- `依据通用经验`: 侧边栏收起状态、无权限空状态。
- `docs/For_Users/project.md#Project`: "All projects can be accessed from the sidebar"
- `依据实测观察`: 侧边栏显示项目/看板层级结构，点击名称可导航

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 从侧边栏查看项目_正向 | for_users | 用户已登录，侧边栏可见 用户已登录，侧边栏可见，且账户下存在至少一个可访问的项目。 | 1. 在左侧侧边栏中，找到目标项目名称。<br>2. 点击该项目名称。<br>1. 在侧边栏中点击项目名称旁的三角形展开项目。<br>2. 点击该项目下的某个看板名称。<br>1. 在侧边栏中找到项目列表<br>2. 点击某个项目名称（如 "Getting started"）<br>1. 展开侧边栏中某个项目的看板列表<br>2. 点击看板名称（如 "Learn 4ga Boards"） | 1. 页面跳转到该项目下的默认看板或看板列表。<br>2. 侧边栏中该项目名称高亮显示（蓝色）。<br>1. 页面跳转到该看板视图。<br>2. 侧边栏中选中的看板名称高亮显示。<br>1. 页面导航到该项目视图<br>2. 侧边栏保持可见<br>1. 页面直接导航到该看板视图 | `docs/For_Users/project.md#Project`: "All of the projects can be accessed from the dashboard view (3) or using the sidebar (2)."<br>`docs/For_Users/sidebar.md#Sidebar`: "You can quickly navigate between different projects/boards by clicking on their names. Selected project/board will be highlighted with blueish color."<br>`docs/For_Users/project.md#Project`: "All projects can be accessed from the sidebar"<br>`依据通用经验`: 侧边栏收起状态、无权限空状态。 |
| 从侧边栏查看项目_反向 | for_users | 用户已登录，侧边栏可见 用户已登录，侧边栏可见，且账户下存在至少一个可访问的项目。 | 1. 将侧边栏隐藏（toggle off）。<br>2. 再次显示侧边栏并查看项目列表。<br>1. 以无任何项目权限的用户身份查看侧边栏。 | 1. 侧边栏重新显示后，项目列表与隐藏前一致。<br>1. 侧边栏中不显示项目列表，或提示空状态。 | `docs/For_Users/project.md#Project`: "All of the projects can be accessed from the dashboard view (3) or using the sidebar (2)."<br>`docs/For_Users/sidebar.md#Sidebar`: "You can quickly navigate between different projects/boards by clicking on their names. Selected project/board will be highlighted with blueish color."<br>`docs/For_Users/project.md#Project`: "All projects can be accessed from the sidebar"<br>`依据通用经验`: 侧边栏收起状态、无权限空状态。 |
