# 从项目快捷菜单添加看板
by: case_designer, case_prospector
功能点编码: fu-project-add-board

## 关联功能
- 编码: fu-project-add-board
- 模块: For Users
- 依赖前置功能点: fc-account-local-login, fu-project-create

## 前置条件
用户已登录，位于项目视图
用户已登录，当前具备某项目的管理员/经理权限，且该项目下暂无看板或允许多个看板。

## 用例列表

### 从项目快捷菜单添加看板 [正向]
步骤:
1. 在 Dashboard 或侧边栏中，将鼠标悬停在目标项目名称上。
2. 点击出现的三点按钮（快捷菜单）。
3. 在菜单中选择添加看板/Add Board 选项。
4. 输入看板名称并确认。

预期:
1. 新看板在该项目下创建成功。
2. 页面自动跳转到新看板视图。
3. 侧边栏中该项目下出现新看板名称。

### 从项目设置中添加看板 [替代]
步骤:
1. 进入项目设置（Project Settings）。
2. 在项目设置页面中找到添加看板入口并创建。

预期:
1. 新看板创建成功并关联到该项目。

### 无管理员权限时尝试添加看板 [负向]
步骤:
1. 以普通成员（非项目管理员/经理）身份悬停项目名称。

预期:
1. 不出现三点快捷菜单，或菜单中无添加看板选项。

### 添加看板时输入空名称 [边界]
步骤:
1. 打开添加看板弹窗，不输入名称直接确认。

预期:
1. 系统拒绝创建，提示名称必填。

### 点击 Add Board 创建看板 [正向]
步骤:
1. 在项目视图中，找到并点击 "Add Board" 按钮
2. 在弹出的输入框中输入看板名称
3. 确认创建

预期:
1. 名称输入框出现（可能有模板选择）
2. 新看板出现在项目视图或自动导航到新看板

### 添加空名称看板 [负向]
步骤:
1. 点击 Add Board 后不输入名称直接确认

预期:
1. 系统拒绝创建空名称看板

## 来源依据
- `docs/For_Users/project.md#Project`: "To access quick menu for the projects (available for project managers) hover over the project name and click three dot button. In this menu you can rename your project, go to project settings or add a new board."
- `依据通用经验`: 空名称校验、无权限保护。
- `docs/For_Users/project.md#Project`: "Use the quick menu in the project to add a new board"
- `依据实测观察`: 项目视图中有 Add Board 按钮

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 从项目快捷菜单添加看板_正向 | for_users | 用户已登录，位于项目视图 用户已登录，当前具备某项目的管理员/经理权限，且该项目下暂无看板或允许多个看板。 | 1. 在 Dashboard 或侧边栏中，将鼠标悬停在目标项目名称上。<br>2. 点击出现的三点按钮（快捷菜单）。<br>3. 在菜单中选择添加看板/Add Board 选项。<br>4. 输入看板名称并确认。<br>1. 进入项目设置（Project Settings）。<br>2. 在项目设置页面中找到添加看板入口并创建。<br>1. 在项目视图中，找到并点击 "Add Board" 按钮<br>2. 在弹出的输入框中输入看板名称<br>3. 确认创建 | 1. 新看板在该项目下创建成功。<br>2. 页面自动跳转到新看板视图。<br>3. 侧边栏中该项目下出现新看板名称。<br>1. 新看板创建成功并关联到该项目。<br>1. 名称输入框出现（可能有模板选择）<br>2. 新看板出现在项目视图或自动导航到新看板 | `docs/For_Users/project.md#Project`: "To access quick menu for the projects (available for project managers) hover over the project name and click three dot button. In this menu you can rename your project, go to project settings or add a new board."<br>`docs/For_Users/project.md#Project`: "Use the quick menu in the project to add a new board"<br>`依据通用经验`: 空名称校验、无权限保护。 |
| 从项目快捷菜单添加看板_反向 | for_users | 用户已登录，位于项目视图 用户已登录，当前具备某项目的管理员/经理权限，且该项目下暂无看板或允许多个看板。 | 1. 以普通成员（非项目管理员/经理）身份悬停项目名称。<br>1. 打开添加看板弹窗，不输入名称直接确认。<br>1. 点击 Add Board 后不输入名称直接确认 | 1. 不出现三点快捷菜单，或菜单中无添加看板选项。<br>1. 系统拒绝创建，提示名称必填。<br>1. 系统拒绝创建空名称看板 | `docs/For_Users/project.md#Project`: "To access quick menu for the projects (available for project managers) hover over the project name and click three dot button. In this menu you can rename your project, go to project settings or add a new board."<br>`docs/For_Users/project.md#Project`: "Use the quick menu in the project to add a new board"<br>`依据通用经验`: 空名称校验、无权限保护。 |
