# 在侧边栏创建新项目
by: case_designer, case_prospector
功能点编码: fu-sidebar-add-project

## 关联功能
- 编码: fu-sidebar-add-project
- 模块: For Users
- 依赖前置功能点: fc-account-local-login

## 前置条件
用户已登录，侧边栏可见
用户已登录，侧边栏可见，且该用户账户具备创建项目的管理员权限。

## 用例列表

### 在侧边栏底部创建新项目 [正向]
步骤:
1. 在侧边栏底部，点击 "+ Add project" 按钮。
2. 在弹出的输入框中输入项目名称。
3. 确认创建。

预期:
1. 新项目创建成功，出现在侧边栏项目列表中。
2. Dashboard 中同步新增项目磁贴。

### 从 Dashboard 创建新项目 [替代]
步骤:
1. 在 Dashboard 视图中，点击右上角的 "+Add project" 按钮并创建。

预期:
1. 创建成功后侧边栏同步更新显示新项目。

### 无管理员权限时按钮不可见 [负向]
步骤:
1. 以普通用户身份（非管理员）查看侧边栏。

预期:
1. "+ Add project" 按钮不显示。

### 输入空项目名称 [边界]
步骤:
1. 点击 "+ Add project" 后不输入任何内容直接确认。

预期:
1. 系统拒绝创建，提示项目名称必填。

### 点击 Add Project 创建项目 [正向]
步骤:
1. 在侧边栏中，找到并点击 "Add Project" 按钮
2. 在弹出的对话框中输入项目名称
3. 点击 "Add Project" 确认

预期:
1. 出现 "Enter project name..." 输入框
2. 新项目出现在侧边栏列表顶部或底部
3. Dashboard 中也同步显示新项目

### 添加空名称项目 [负向]
步骤:
1. 打开 Add Project 对话框后不输入名称直接确认

预期:
1. 系统拒绝创建空名称项目

## 来源依据
- `docs/For_Users/sidebar.md#Sidebar`: "If you have appriopriate permissions, the buttons `+ Add project` and `+ Add board` will be visible at the bottom of the sidebar."
- `docs/For_Users/project.md#Project`: "To create a project, simply click on the '+Add project' button. This button is located at the bottom of the sidebar or at the top-right corner while you are in the dashboard."
- `依据通用经验`: 空名称校验、无权限保护。
- `docs/For_Users/sidebar.md#Sidebar`: "Click Add Project in the sidebar to create a new project"
- `依据实测观察`: 侧边栏中有 Add Project 按钮，点击后弹出含 "Enter project name..." 的对话框

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 在侧边栏创建新项目_正向 | for_users | 用户已登录，侧边栏可见 用户已登录，侧边栏可见，且该用户账户具备创建项目的管理员权限。 | 1. 在侧边栏底部，点击 "+ Add project" 按钮。<br>2. 在弹出的输入框中输入项目名称。<br>3. 确认创建。<br>1. 在 Dashboard 视图中，点击右上角的 "+Add project" 按钮并创建。<br>1. 在侧边栏中，找到并点击 "Add Project" 按钮<br>2. 在弹出的对话框中输入项目名称<br>3. 点击 "Add Project" 确认 | 1. 新项目创建成功，出现在侧边栏项目列表中。<br>2. Dashboard 中同步新增项目磁贴。<br>1. 创建成功后侧边栏同步更新显示新项目。<br>1. 出现 "Enter project name..." 输入框<br>2. 新项目出现在侧边栏列表顶部或底部<br>3. Dashboard 中也同步显示新项目 | `docs/For_Users/sidebar.md#Sidebar`: "If you have appriopriate permissions, the buttons `+ Add project` and `+ Add board` will be visible at the bottom of the sidebar."<br>`docs/For_Users/project.md#Project`: "To create a project, simply click on the '+Add project' button. This button is located at the bottom of the sidebar or at the top-right corner while you are in the dashboard."<br>`docs/For_Users/sidebar.md#Sidebar`: "Click Add Project in the sidebar to create a new project"<br>`依据通用经验`: 空名称校验、无权限保护。 |
| 在侧边栏创建新项目_反向 | for_users | 用户已登录，侧边栏可见 用户已登录，侧边栏可见，且该用户账户具备创建项目的管理员权限。 | 1. 以普通用户身份（非管理员）查看侧边栏。<br>1. 点击 "+ Add project" 后不输入任何内容直接确认。<br>1. 打开 Add Project 对话框后不输入名称直接确认 | 1. "+ Add project" 按钮不显示。<br>1. 系统拒绝创建，提示项目名称必填。<br>1. 系统拒绝创建空名称项目 | `docs/For_Users/sidebar.md#Sidebar`: "If you have appriopriate permissions, the buttons `+ Add project` and `+ Add board` will be visible at the bottom of the sidebar."<br>`docs/For_Users/project.md#Project`: "To create a project, simply click on the '+Add project' button. This button is located at the bottom of the sidebar or at the top-right corner while you are in the dashboard."<br>`docs/For_Users/sidebar.md#Sidebar`: "Click Add Project in the sidebar to create a new project"<br>`依据通用经验`: 空名称校验、无权限保护。 |
