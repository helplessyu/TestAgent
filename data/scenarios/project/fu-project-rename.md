# 重命名项目
by: case_designer, case_prospector
功能点编码: fu-project-rename

## 关联功能
- 编码: fu-project-rename
- 模块: 项目管理
- 依赖前置功能点: fu-project-create, fc-account-local-login, fu-sidebar-nav

## 前置条件
1. 用户已登录且为目标项目的管理员。
2. 目标项目已存在且名称不是系统保留词。
用户已登录且至少拥有一个可管理项目，并已进入该项目 Settings 页面。

## 用例列表

### 从快捷菜单重命名项目 [正向]
步骤:
1. 以管理员身份登录系统。
2. 在 Dashboard 或侧边栏中鼠标悬停目标项目名称。
3. 点击项目名称旁出现的三点按钮。
4. 在快捷菜单中选择 Rename。
5. 输入有效的新项目名称。
6. 保存新名称。

预期:
1. 新名称保存成功。
2. Dashboard 中该项目磁贴名称同步更新。
3. 侧边栏中该项目名称同步更新。
4. 进入项目看板页，顶部项目名称显示为新名称。
5. 其他用户刷新页面后看到新名称。

### 从 Project Settings 重命名项目 [替代]
步骤:
1. 以管理员身份进入目标项目的 Project Settings 页。
2. 找到 Name 输入框。
3. 清空原名称并输入新名称。
4. 点击保存按钮。

预期:
1. 名称保存成功，页面提示保存成功（若适用）。
2. 各处显示的项目名称同步更新为新的名称。

### 输入最大允许长度名称 [边界]
步骤:
1. 进入项目重命名界面。
2. 输入达到系统最大字符长度限制的项目名称。
3. 保存。

预期:
1. 保存成功，名称完整显示。
2. 无截断或乱码。

### 输入包含特殊字符的名称 [边界]
步骤:
1. 进入项目重命名界面。
2. 输入包含空格、横线、下划线及中英文混排的名称。
3. 保存。

预期:
1. 名称正常保存。
2. 在 Dashboard、侧边栏、看板顶部均能正确显示。

### 重命名为空字符串 [负向]
步骤:
1. 进入项目重命名界面。
2. 清空 Name 输入框，使其为空。
3. 点击保存。

预期:
1. 系统提示项目名称不能为空。
2. 保存失败，项目名称保持原样。

### 非管理员尝试重命名项目 [负向]
步骤:
1. 以非管理员身份登录。
2. 在 Dashboard 或侧边栏悬停目标项目名称。
3. 查看是否出现三点菜单及 Rename 选项。
4. 尝试通过 URL 直接进入项目设置页修改 Name 字段。

预期:
1. 悬停项目名时未显示三点菜单，或菜单中无 Rename 选项。
2. 设置页中 Name 字段不可编辑或无保存按钮。
3. 页面提示缺少管理员权限。

### 重命名为与现有项目同名 [负向]
步骤:
1. 以管理员身份进入项目重命名界面。
2. 输入当前实例中已存在的另一项目名称。
3. 点击保存。

预期:
1. 系统提示项目名称已存在，保存失败。
2. 当前项目名称保持原样，未发生变更。

### 正常重命名项目 [正向]
步骤:
1. 在项目 Settings 页面的 Name 区域，清除当前名称。
2. 输入新的项目名称（如 "Test Project CP"）。
3. 点击 "Save" 按钮。

预期:
1. 当输入框内容与原名称不同时，"Save" 按钮从 disabled 变为 enabled。
2. 点击 Save 后通过网络请求更新项目名称。
3. 页面标题、侧边栏项目链接、页面各处项目名称同步更新为新的名称。

### 从项目详情页进入后重命名 [替代]
步骤:
1. 从 Dashboard 点击进入项目详情页 (/projects/:id)。
2. 点击 "Project Settings" 链接进入设置页。
3. 修改项目名称并保存。

预期:
1. 成功进入项目 Settings 页面。
2. 重命名操作生效，与从侧边栏 Edit Project 进入的效果一致。

### 名称为空时保存 [边界]
步骤:
1. 在 Name 输入框中清空所有内容。
2. 点击 "Save" 按钮。

预期:
1. Save 按钮在输入框为空时仍为 enabled。
2. 点击 Save 后页面无明显报错，但项目名称未实际更新为空（可能后端拒绝或前端未发送有效请求）。
3. 刷新页面后名称恢复为之前有效的名称或被清空。

### 超长名称保存 [边界]
步骤:
1. 在 Name 输入框中输入极长的项目名称（如超过 90 个字符）。
2. 点击 "Save" 按钮。

预期:
1. 超长名称可被成功保存，WebSocket 返回完整名称。
2. 页面标题和侧边栏显示完整超长名称。
3. 项目详情页中的项目名称可能被截断显示（如 "A very long project…"）。

### 输入仅空白字符 [负向]
步骤:
1. 在 Name 输入框中输入仅包含空格或制表符的内容。
2. 点击 "Save" 按钮。

预期:
1. 系统应拒绝保存纯空白名称，或自动 trim 后若为空则不更新。
2. 页面显示原名称或提示名称不能为空。

## 来源依据
- `docs/For_Users/project.md#Project`: "To access quick menu for the projects (available for project managers) hover over the project name and click three dot button. In this menu you can rename your project, go to [project settings](./project-settings) or add a new [board](./board)."
- `docs/For_Users/project.md#Project`: "NOTE: If you don't see the option to create project it means you lack the administrator rights. In this case you can only use the projects you were already added to by the administrator."
- `docs/For_Users/project.md#Project`: "In addition, if you have administration rights to any of the projects, you can customize them in [project settings](./project-settings)."
- `依据通用经验`: 适用于空值校验、权限控制、名称唯一性校验、特殊字符处理等场景。
- `docs/For_Users/project.md#Project`: "If you ever wish to come back to dashboard view, you can do so by clicking 4ga Boards logo in header (1). In addition, if you have administration rights to any of the projects, you can customize them in [project settings]."
- `依据实测观察`: 点击 Save 后通过 WebSocket patch 更新项目名称，页面无刷新同步变更。

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 重命名项目_正向 | project | 1. 用户已登录且为目标项目的管理员。 2. 目标项目已存在且名称不是系统保留词。 用户已登录且至少拥有一个可管理项目，并已进入该项目 Settings 页面。 | 1. 以管理员身份登录系统。<br>2. 在 Dashboard 或侧边栏中鼠标悬停目标项目名称。<br>3. 点击项目名称旁出现的三点按钮。<br>4. 在快捷菜单中选择 Rename。<br>5. 输入有效的新项目名称。<br>6. 保存新名称。<br>1. 以管理员身份进入目标项目的 Project Settings 页。<br>2. 找到 Name 输入框。<br>3. 清空原名称并输入新名称。<br>4. 点击保存按钮。<br>1. 在项目 Settings 页面的 Name 区域，清除当前名称。<br>2. 输入新的项目名称（如 "Test Project CP"）。<br>3. 点击 "Save" 按钮。<br>1. 从 Dashboard 点击进入项目详情页 (/projects/:id)。<br>2. 点击 "Project Settings" 链接进入设置页。<br>3. 修改项目名称并保存。 | 1. 新名称保存成功。<br>2. Dashboard 中该项目磁贴名称同步更新。<br>3. 侧边栏中该项目名称同步更新。<br>4. 进入项目看板页，顶部项目名称显示为新名称。<br>5. 其他用户刷新页面后看到新名称。<br>1. 名称保存成功，页面提示保存成功（若适用）。<br>2. 各处显示的项目名称同步更新为新的名称。<br>1. 当输入框内容与原名称不同时，"Save" 按钮从 disabled 变为 enabled。<br>2. 点击 Save 后通过网络请求更新项目名称。<br>3. 页面标题、侧边栏项目链接、页面各处项目名称同步更新为新的名称。<br>1. 成功进入项目 Settings 页面。<br>2. 重命名操作生效，与从侧边栏 Edit Project 进入的效果一致。 | `docs/For_Users/project.md#Project`: "To access quick menu for the projects (available for project managers) hover over the project name and click three dot button. In this menu you can rename your project, go to [project settings](./project-settings) or add a new [board](./board)."<br>`docs/For_Users/project.md#Project`: "NOTE: If you don't see the option to create project it means you lack the administrator rights. In this case you can only use the projects you were already added to by the administrator."<br>`docs/For_Users/project.md#Project`: "In addition, if you have administration rights to any of the projects, you can customize them in [project settings](./project-settings)."<br>`docs/For_Users/project.md#Project`: "If you ever wish to come back to dashboard view, you can do so by clicking 4ga Boards logo in header (1). In addition, if you have administration rights to any of the projects, you can customize them in [project settings]."<br>`依据通用经验`: 适用于空值校验、权限控制、名称唯一性校验、特殊字符处理等场景。 |
| 重命名项目_反向 | project | 1. 用户已登录且为目标项目的管理员。 2. 目标项目已存在且名称不是系统保留词。 用户已登录且至少拥有一个可管理项目，并已进入该项目 Settings 页面。 | 1. 进入项目重命名界面。<br>2. 输入达到系统最大字符长度限制的项目名称。<br>3. 保存。<br>1. 进入项目重命名界面。<br>2. 输入包含空格、横线、下划线及中英文混排的名称。<br>3. 保存。<br>1. 进入项目重命名界面。<br>2. 清空 Name 输入框，使其为空。<br>3. 点击保存。<br>1. 以非管理员身份登录。<br>2. 在 Dashboard 或侧边栏悬停目标项目名称。<br>3. 查看是否出现三点菜单及 Rename 选项。<br>4. 尝试通过 URL 直接进入项目设置页修改 Name 字段。<br>1. 以管理员身份进入项目重命名界面。<br>2. 输入当前实例中已存在的另一项目名称。<br>3. 点击保存。<br>1. 在 Name 输入框中清空所有内容。<br>2. 点击 "Save" 按钮。<br>1. 在 Name 输入框中输入极长的项目名称（如超过 90 个字符）。<br>2. 点击 "Save" 按钮。<br>1. 在 Name 输入框中输入仅包含空格或制表符的内容。<br>2. 点击 "Save" 按钮。 | 1. 保存成功，名称完整显示。<br>2. 无截断或乱码。<br>1. 名称正常保存。<br>2. 在 Dashboard、侧边栏、看板顶部均能正确显示。<br>1. 系统提示项目名称不能为空。<br>2. 保存失败，项目名称保持原样。<br>1. 悬停项目名时未显示三点菜单，或菜单中无 Rename 选项。<br>2. 设置页中 Name 字段不可编辑或无保存按钮。<br>3. 页面提示缺少管理员权限。<br>1. 系统提示项目名称已存在，保存失败。<br>2. 当前项目名称保持原样，未发生变更。<br>1. Save 按钮在输入框为空时仍为 enabled。<br>2. 点击 Save 后页面无明显报错，但项目名称未实际更新为空（可能后端拒绝或前端未发送有效请求）。<br>3. 刷新页面后名称恢复为之前有效的名称或被清空。<br>1. 超长名称可被成功保存，WebSocket 返回完整名称。<br>2. 页面标题和侧边栏显示完整超长名称。<br>3. 项目详情页中的项目名称可能被截断显示（如 "A very long project…"）。<br>1. 系统应拒绝保存纯空白名称，或自动 trim 后若为空则不更新。<br>2. 页面显示原名称或提示名称不能为空。 | `docs/For_Users/project.md#Project`: "To access quick menu for the projects (available for project managers) hover over the project name and click three dot button. In this menu you can rename your project, go to [project settings](./project-settings) or add a new [board](./board)."<br>`docs/For_Users/project.md#Project`: "NOTE: If you don't see the option to create project it means you lack the administrator rights. In this case you can only use the projects you were already added to by the administrator."<br>`docs/For_Users/project.md#Project`: "In addition, if you have administration rights to any of the projects, you can customize them in [project settings](./project-settings)."<br>`docs/For_Users/project.md#Project`: "If you ever wish to come back to dashboard view, you can do so by clicking 4ga Boards logo in header (1). In addition, if you have administration rights to any of the projects, you can customize them in [project settings]."<br>`依据通用经验`: 适用于空值校验、权限控制、名称唯一性校验、特殊字符处理等场景。 |
