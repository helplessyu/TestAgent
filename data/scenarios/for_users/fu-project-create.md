# 创建新项目
by: case_designer, case_prospector
功能点编码: fu-project-create

## 关联功能
- 编码: fu-project-create
- 模块: For Users
- 依赖前置功能点: fc-account-local-login

## 前置条件
用户已登录
用户已登录，且该用户账户具备创建项目的管理员权限。

## 用例列表

### 从侧边栏创建新项目 [正向]
步骤:
1. 在左侧侧边栏底部，点击 "+ Add project" 按钮。
2. 在弹出的输入框中输入项目名称。
3. 确认创建。

预期:
1. 新项目创建成功，出现在侧边栏项目列表中。

### 从 Dashboard 创建新项目 [替代]
步骤:
1. 在 Dashboard 视图中，点击右上角的 "+Add project" 按钮。
2. 输入项目名称并确认。

预期:
1. 新项目创建成功，Dashboard 中新增项目磁贴。

### 创建后进入项目 [替代]
步骤:
1. 创建新项目后，点击侧边栏或 Dashboard 中的项目名称。

预期:
1. 进入该项目，默认显示看板视图或看板创建提示（若为空项目）。

### 创建空名称项目 [边界]
步骤:
1. 打开创建项目弹窗，不输入任何内容直接确认。

预期:
1. 系统拒绝创建，提示项目名称必填。

### 无管理员权限时创建项目 [负向]
步骤:
1. 以普通用户身份（非管理员）查看侧边栏和 Dashboard。

预期:
1. "+ Add project" 按钮不可见，或点击后提示权限不足。

### 点击 Add Project 创建项目 [正向]
步骤:
1. 在 Dashboard 或侧边栏中，点击 "Add Project" 按钮
2. 在弹出的对话框中输入项目名称
3. 点击 "Add Project" 确认

预期:
1. 弹出 "Add Project" 对话框，包含 "Enter project name..." 输入框
2. 新项目名称显示在输入框中
3. 新项目出现在 Dashboard 和侧边栏中

### 创建空名称项目 [负向]
步骤:
1. 打开 Add Project 对话框
2. 不输入名称直接点击 Add Project

预期:
1. 系统拒绝创建空名称项目

### 创建重复名称项目 [负向]
步骤:
1. 输入一个已存在的项目名称
2. 点击 Add Project

预期:
1. 系统允许创建（项目可同名）或给出提示（观察实际行为）

## 来源依据
- `docs/For_Users/project.md#Project`: "To create a project, simply click on the '+Add project' button. This button is located at the bottom of the sidebar or at the top-right corner while you are in the dashboard. After clicking one of the buttons, the prompt for naming the project will appear."
- `docs/For_Users/project.md#Project`: "NOTE: If you don't see the option to create project it means you lack the administrator rights. In this case you can only use the projects you were already added to by the administrator."
- `依据通用经验`: 空名称校验。
- `docs/For_Users/project.md#Project`: "Click Add Project to create a new project"
- `依据实测观察`: 点击 Add Project 后出现对话框，含 "Enter project name..." 输入框和 Add Project/Close 按钮

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 创建新项目_正向 | for_users | 用户已登录 用户已登录，且该用户账户具备创建项目的管理员权限。 | 1. 在左侧侧边栏底部，点击 "+ Add project" 按钮。<br>2. 在弹出的输入框中输入项目名称。<br>3. 确认创建。<br>1. 在 Dashboard 视图中，点击右上角的 "+Add project" 按钮。<br>2. 输入项目名称并确认。<br>1. 创建新项目后，点击侧边栏或 Dashboard 中的项目名称。<br>1. 在 Dashboard 或侧边栏中，点击 "Add Project" 按钮<br>2. 在弹出的对话框中输入项目名称<br>3. 点击 "Add Project" 确认 | 1. 新项目创建成功，出现在侧边栏项目列表中。<br>1. 新项目创建成功，Dashboard 中新增项目磁贴。<br>1. 进入该项目，默认显示看板视图或看板创建提示（若为空项目）。<br>1. 弹出 "Add Project" 对话框，包含 "Enter project name..." 输入框<br>2. 新项目名称显示在输入框中<br>3. 新项目出现在 Dashboard 和侧边栏中 | `docs/For_Users/project.md#Project`: "To create a project, simply click on the '+Add project' button. This button is located at the bottom of the sidebar or at the top-right corner while you are in the dashboard. After clicking one of the buttons, the prompt for naming the project will appear."<br>`docs/For_Users/project.md#Project`: "NOTE: If you don't see the option to create project it means you lack the administrator rights. In this case you can only use the projects you were already added to by the administrator."<br>`docs/For_Users/project.md#Project`: "Click Add Project to create a new project"<br>`依据通用经验`: 空名称校验。 |
| 创建新项目_反向 | for_users | 用户已登录 用户已登录，且该用户账户具备创建项目的管理员权限。 | 1. 打开创建项目弹窗，不输入任何内容直接确认。<br>1. 以普通用户身份（非管理员）查看侧边栏和 Dashboard。<br>1. 打开 Add Project 对话框<br>2. 不输入名称直接点击 Add Project<br>1. 输入一个已存在的项目名称<br>2. 点击 Add Project | 1. 系统拒绝创建，提示项目名称必填。<br>1. "+ Add project" 按钮不可见，或点击后提示权限不足。<br>1. 系统拒绝创建空名称项目<br>1. 系统允许创建（项目可同名）或给出提示（观察实际行为） | `docs/For_Users/project.md#Project`: "To create a project, simply click on the '+Add project' button. This button is located at the bottom of the sidebar or at the top-right corner while you are in the dashboard. After clicking one of the buttons, the prompt for naming the project will appear."<br>`docs/For_Users/project.md#Project`: "NOTE: If you don't see the option to create project it means you lack the administrator rights. In this case you can only use the projects you were already added to by the administrator."<br>`docs/For_Users/project.md#Project`: "Click Add Project to create a new project"<br>`依据通用经验`: 空名称校验。 |
