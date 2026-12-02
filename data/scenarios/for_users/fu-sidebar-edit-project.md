# 在侧边栏编辑项目
by: case_designer, case_prospector
功能点编码: fu-sidebar-edit-project

## 关联功能
- 编码: fu-sidebar-edit-project
- 模块: For Users
- 依赖前置功能点: fc-account-local-login

## 前置条件
用户已登录，侧边栏可见
用户已登录，侧边栏可见，且用户具备编辑目标项目的管理员/经理权限。

## 用例列表

### 通过三点菜单编辑项目名称 [正向]
步骤:
1. 在侧边栏中，将鼠标悬停在目标项目名称上。
2. 点击出现的三点按钮（快捷菜单）。
3. 选择重命名/Rename 或进入项目设置。
4. 修改项目名称。
5. 确认保存。

预期:
1. 项目名称更新成功。
2. 侧边栏中该项目名称同步更新。
3. Dashboard 中的项目磁贴名称同步更新。

### 从快捷菜单进入项目设置 [替代]
步骤:
1. 在项目三点菜单中选择 "Project Settings"。

预期:
1. 页面跳转到项目设置页面，可进一步修改项目配置。

### 无权限用户尝试编辑 [负向]
步骤:
1. 以普通成员身份悬停项目名称。

预期:
1. 不出现三点快捷菜单，或菜单中无编辑/重命名选项。

### 编辑时清空项目名称 [边界]
步骤:
1. 在重命名弹窗中删除项目名称全部内容。
2. 尝试保存。

预期:
1. 系统拒绝保存空名称，提示必填。

### 点击 Edit Project 修改项目 [正向]
步骤:
1. 在侧边栏中，将鼠标悬停在某个项目名称上
2. 点击出现的 "Edit Project" (铅笔/ellipsis) 图标
3. 在弹出的菜单/弹窗中修改项目名称
4. 确认保存

预期:
1. 编辑图标在悬停时可见
2. 出现编辑菜单或弹窗
3. 新名称被保存
4. 侧边栏和 Dashboard 中项目名称同步更新

## 来源依据
- `docs/For_Users/sidebar.md#Sidebar`: "You can edit project/board within sidebar using a three-dot menu (see project and board)."
- `docs/For_Users/project.md#Project`: "To access quick menu for the projects (available for project managers) hover over the project name and click three dot button. In this menu you can rename your project, go to project settings or add a new board."
- `依据通用经验`: 无权限保护、空名称校验。
- `docs/For_Users/sidebar.md#Sidebar`: "Hover over a project name and click the Edit Project icon to rename it"
- `依据实测观察`: 侧边栏中项目旁有 Edit Project 按钮

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 在侧边栏编辑项目_正向 | for_users | 用户已登录，侧边栏可见 用户已登录，侧边栏可见，且用户具备编辑目标项目的管理员/经理权限。 | 1. 在侧边栏中，将鼠标悬停在目标项目名称上。<br>2. 点击出现的三点按钮（快捷菜单）。<br>3. 选择重命名/Rename 或进入项目设置。<br>4. 修改项目名称。<br>5. 确认保存。<br>1. 在项目三点菜单中选择 "Project Settings"。<br>1. 在侧边栏中，将鼠标悬停在某个项目名称上<br>2. 点击出现的 "Edit Project" (铅笔/ellipsis) 图标<br>3. 在弹出的菜单/弹窗中修改项目名称<br>4. 确认保存 | 1. 项目名称更新成功。<br>2. 侧边栏中该项目名称同步更新。<br>3. Dashboard 中的项目磁贴名称同步更新。<br>1. 页面跳转到项目设置页面，可进一步修改项目配置。<br>1. 编辑图标在悬停时可见<br>2. 出现编辑菜单或弹窗<br>3. 新名称被保存<br>4. 侧边栏和 Dashboard 中项目名称同步更新 | `docs/For_Users/sidebar.md#Sidebar`: "You can edit project/board within sidebar using a three-dot menu (see project and board)."<br>`docs/For_Users/project.md#Project`: "To access quick menu for the projects (available for project managers) hover over the project name and click three dot button. In this menu you can rename your project, go to project settings or add a new board."<br>`docs/For_Users/sidebar.md#Sidebar`: "Hover over a project name and click the Edit Project icon to rename it"<br>`依据通用经验`: 无权限保护、空名称校验。 |
| 在侧边栏编辑项目_反向 | for_users | 用户已登录，侧边栏可见 用户已登录，侧边栏可见，且用户具备编辑目标项目的管理员/经理权限。 | 1. 以普通成员身份悬停项目名称。<br>1. 在重命名弹窗中删除项目名称全部内容。<br>2. 尝试保存。 | 1. 不出现三点快捷菜单，或菜单中无编辑/重命名选项。<br>1. 系统拒绝保存空名称，提示必填。 | `docs/For_Users/sidebar.md#Sidebar`: "You can edit project/board within sidebar using a three-dot menu (see project and board)."<br>`docs/For_Users/project.md#Project`: "To access quick menu for the projects (available for project managers) hover over the project name and click three dot button. In this menu you can rename your project, go to project settings or add a new board."<br>`docs/For_Users/sidebar.md#Sidebar`: "Hover over a project name and click the Edit Project icon to rename it"<br>`依据通用经验`: 无权限保护、空名称校验。 |
