# 点击项目/看板名称导航
by: case_designer, case_prospector
功能点编码: fu-sidebar-nav

## 关联功能
- 编码: fu-sidebar-nav
- 模块: For Users
- 依赖前置功能点: fc-account-local-login

## 前置条件
用户已登录，侧边栏可见
用户已登录，侧边栏可见，且侧边栏中存在至少一个可访问的项目或看板。

## 用例列表

### 点击项目名称导航 [正向]
步骤:
1. 在侧边栏中，点击目标项目的名称。

预期:
1. 页面跳转到该项目下的默认看板或看板列表。
2. 侧边栏中该项目名称高亮显示（蓝色）。

### 点击看板名称导航 [替代]
步骤:
1. 在侧边栏中展开某个项目。
2. 点击该项目下的看板名称。

预期:
1. 页面跳转到该看板视图。
2. 侧边栏中该看板名称高亮显示。

### 导航后返回 Dashboard [替代]
步骤:
1. 点击顶部 4ga Boards logo 返回 Dashboard。

预期:
1. 页面返回 Dashboard，侧边栏中高亮状态可能保持或取消（以系统实现为准）。

### 点击无权限的项目/看板 [负向]
步骤:
1. 用户侧边栏中若因缓存等原因显示已失去权限的项目，尝试点击。

预期:
1. 系统提示权限不足或页面拒绝访问。

### 点击项目名称导航到项目 [正向]
步骤:
1. 在侧边栏中，点击某个项目名称（如 "Getting started"）

预期:
1. 主内容区导航到该项目视图，显示项目下的看板列表

### 点击看板名称直接导航到看板 [替代]
步骤:
1. 在侧边栏中，展开某个项目的看板列表
2. 点击某个看板名称（如 "Learn 4ga Boards"）

预期:
1. 主内容区直接导航到该看板视图

### 点击已隐藏侧边栏时导航 [负向]
步骤:
1. 先隐藏侧边栏
2. 尝试点击项目/看板名称

预期:
1. 侧边栏隐藏时无法直接点击，需先显示侧边栏

## 来源依据
- `docs/For_Users/sidebar.md#Sidebar`: "You can quickly navigate between different projects/boards by clicking on their names. Selected project/board will be highlighted with blueish color."
- `docs/For_Users/project.md#Project`: "If you ever wish to come back to dashboard view, you can do so by clicking 4ga Boards logo in header (1)."
- `依据通用经验`: 权限变更后访问控制。
- `docs/For_Users/sidebar.md#Sidebar`: "Click on a project or board name in the sidebar to navigate directly to it"
- `依据实测观察`: 侧边栏中项目名称和看板名称可点击，点击后页面导航到对应视图

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 点击项目/看板名称导航_正向 | for_users | 用户已登录，侧边栏可见 用户已登录，侧边栏可见，且侧边栏中存在至少一个可访问的项目或看板。 | 1. 在侧边栏中，点击目标项目的名称。<br>1. 在侧边栏中展开某个项目。<br>2. 点击该项目下的看板名称。<br>1. 点击顶部 4ga Boards logo 返回 Dashboard。<br>1. 在侧边栏中，点击某个项目名称（如 "Getting started"）<br>1. 在侧边栏中，展开某个项目的看板列表<br>2. 点击某个看板名称（如 "Learn 4ga Boards"） | 1. 页面跳转到该项目下的默认看板或看板列表。<br>2. 侧边栏中该项目名称高亮显示（蓝色）。<br>1. 页面跳转到该看板视图。<br>2. 侧边栏中该看板名称高亮显示。<br>1. 页面返回 Dashboard，侧边栏中高亮状态可能保持或取消（以系统实现为准）。<br>1. 主内容区导航到该项目视图，显示项目下的看板列表<br>1. 主内容区直接导航到该看板视图 | `docs/For_Users/sidebar.md#Sidebar`: "You can quickly navigate between different projects/boards by clicking on their names. Selected project/board will be highlighted with blueish color."<br>`docs/For_Users/project.md#Project`: "If you ever wish to come back to dashboard view, you can do so by clicking 4ga Boards logo in header (1)."<br>`docs/For_Users/sidebar.md#Sidebar`: "Click on a project or board name in the sidebar to navigate directly to it"<br>`依据通用经验`: 权限变更后访问控制。 |
| 点击项目/看板名称导航_反向 | for_users | 用户已登录，侧边栏可见 用户已登录，侧边栏可见，且侧边栏中存在至少一个可访问的项目或看板。 | 1. 用户侧边栏中若因缓存等原因显示已失去权限的项目，尝试点击。<br>1. 先隐藏侧边栏<br>2. 尝试点击项目/看板名称 | 1. 系统提示权限不足或页面拒绝访问。<br>1. 侧边栏隐藏时无法直接点击，需先显示侧边栏 | `docs/For_Users/sidebar.md#Sidebar`: "You can quickly navigate between different projects/boards by clicking on their names. Selected project/board will be highlighted with blueish color."<br>`docs/For_Users/project.md#Project`: "If you ever wish to come back to dashboard view, you can do so by clicking 4ga Boards logo in header (1)."<br>`docs/For_Users/sidebar.md#Sidebar`: "Click on a project or board name in the sidebar to navigate directly to it"<br>`依据通用经验`: 权限变更后访问控制。 |
