# 从 Dashboard 查看项目
by: case_designer, case_prospector
功能点编码: fu-project-access-dashboard

## 关联功能
- 编码: fu-project-access-dashboard
- 模块: For Users
- 依赖前置功能点: fc-account-local-login

## 前置条件
用户已登录，位于 Dashboard 页面
用户已登录，账户下存在至少一个可访问的项目。

## 用例列表

### 点击 Dashboard 项目磁贴进入项目 [正向]
步骤:
1. 用户在 Dashboard 视图中，找到目标项目的磁贴。
2. 点击该项目磁贴。

预期:
1. 页面跳转到该项目下的默认看板视图（或看板列表）。
2. 页面上方或侧边栏显示当前项目名称。

### Dashboard 中查看多个项目 [正向]
步骤:
1. 在 Dashboard 中浏览多个项目磁贴。

预期:
1. 所有用户有权限访问的项目均显示在 Dashboard 中。
2. 每个磁贴显示项目名称及相关信息。

### 点击 4ga Boards  logo 返回 Dashboard [替代]
步骤:
1. 在看板视图或项目内任意页面，点击顶部导航栏的 4ga Boards  logo。

预期:
1. 页面返回 Dashboard 视图。

### 无项目可访问时 Dashboard 状态 [边界]
步骤:
1. 新注册/尚无项目权限的用户查看 Dashboard。

预期:
1. Dashboard 显示空状态提示（例如：无项目、请联系管理员添加）。

### 点击项目链接进入项目 [正向]
步骤:
1. 在 Dashboard 页面，找到项目列表
2. 点击某个项目名称（如 "Getting started"）

预期:
1. 页面导航到该项目视图
2. 显示项目内的所有看板列表

### 点击 4ga Boards logo 返回 Dashboard [替代]
步骤:
1. 在任意页面点击顶部的 4ga Boards logo
2. 观察页面跳转

预期:
1. 页面返回到 Dashboard
2. 可再次点击项目进入

## 来源依据
- `docs/For_Users/project.md#Project`: "All of the projects can be accessed from the dashboard view (3) or using the sidebar (2)."
- `docs/For_Users/project.md#Project`: "If you ever wish to come back to dashboard view, you can do so by clicking 4ga Boards logo in header (1)."
- `依据通用经验`: 空状态边界。
- `docs/For_Users/project.md#Project`: "All projects can be accessed from the dashboard view"
- `依据实测观察`: Dashboard 显示项目名称列表，点击后进入项目视图

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 从 Dashboard 查看项目_正向 | for_users | 用户已登录，位于 Dashboard 页面 用户已登录，账户下存在至少一个可访问的项目。 | 1. 用户在 Dashboard 视图中，找到目标项目的磁贴。<br>2. 点击该项目磁贴。<br>1. 在 Dashboard 中浏览多个项目磁贴。<br>1. 在看板视图或项目内任意页面，点击顶部导航栏的 4ga Boards  logo。<br>1. 在 Dashboard 页面，找到项目列表<br>2. 点击某个项目名称（如 "Getting started"）<br>1. 在任意页面点击顶部的 4ga Boards logo<br>2. 观察页面跳转 | 1. 页面跳转到该项目下的默认看板视图（或看板列表）。<br>2. 页面上方或侧边栏显示当前项目名称。<br>1. 所有用户有权限访问的项目均显示在 Dashboard 中。<br>2. 每个磁贴显示项目名称及相关信息。<br>1. 页面返回 Dashboard 视图。<br>1. 页面导航到该项目视图<br>2. 显示项目内的所有看板列表<br>1. 页面返回到 Dashboard<br>2. 可再次点击项目进入 | `docs/For_Users/project.md#Project`: "All of the projects can be accessed from the dashboard view (3) or using the sidebar (2)."<br>`docs/For_Users/project.md#Project`: "If you ever wish to come back to dashboard view, you can do so by clicking 4ga Boards logo in header (1)."<br>`docs/For_Users/project.md#Project`: "All projects can be accessed from the dashboard view"<br>`依据通用经验`: 空状态边界。 |
| 从 Dashboard 查看项目_反向 | for_users | 用户已登录，位于 Dashboard 页面 用户已登录，账户下存在至少一个可访问的项目。 | 1. 新注册/尚无项目权限的用户查看 Dashboard。 | 1. Dashboard 显示空状态提示（例如：无项目、请联系管理员添加）。 | `docs/For_Users/project.md#Project`: "All of the projects can be accessed from the dashboard view (3) or using the sidebar (2)."<br>`docs/For_Users/project.md#Project`: "If you ever wish to come back to dashboard view, you can do so by clicking 4ga Boards logo in header (1)."<br>`docs/For_Users/project.md#Project`: "All projects can be accessed from the dashboard view"<br>`依据通用经验`: 空状态边界。 |
