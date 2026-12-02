# 设置项目管理者（添加用户）
by: case_designer, case_prospector
功能点编码: fc-project-managers

## 关联功能
- 编码: fc-project-managers
- 模块: 项目管理
- 依赖前置功能点: fu-project-create, fc-account-local-login, fu-sidebar-nav

## 前置条件
1. 用户已登录且为目标项目管理员。
2. 目标项目已存在。
3. 系统中存在至少一位其他用户可供添加为管理者。
用户已登录且为项目管理者，并已进入该项目 Settings 页面。

## 用例列表

### 添加现有用户为项目管理者 [正向]
步骤:
1. 以管理员身份登录并进入目标项目的 Project Settings 页。
2. 定位到 Managers 区域。
3. 点击 Add User 按钮。
4. 在弹出的用户列表中选择目标用户。
5. 确认添加。

预期:
1. 目标用户出现在 Managers 列表中。
2. 该用户获得项目管理者权限，可访问并管理项目设置。
3. 其他管理员刷新页面后可在 Managers 列表中看到新增用户。

### 通过输入用户名/邮箱搜索并添加 [替代]
步骤:
1. 进入项目设置 Managers 区，点击 Add User。
2. 在搜索输入框中输入目标用户的用户名或邮箱。
3. 从搜索结果中选择匹配用户。
4. 点击确认添加。

预期:
1. 搜索结果准确匹配输入的用户名/邮箱。
2. 添加成功后该用户出现在 Managers 列表中。
3. 搜索无结果时列表为空。

### 添加已是管理者的用户 [边界]
步骤:
1. 进入项目设置 Managers 区。
2. 点击 Add User，选择一位已存在于 Managers 列表中的用户（若系统允许重复选择）。
3. 确认添加。

预期:
1. 系统提示该用户已是管理者，或不允许重复选择。
2. Managers 列表中无重复条目。
3. 列表状态保持正常。

### 添加不存在的用户 [负向]
步骤:
1. 进入项目设置 Managers 区，点击 Add User。
2. 在搜索框中输入不存在的用户名或邮箱。
3. 尝试确认添加。

预期:
1. 搜索无结果或提示用户不存在。
2. 无法完成添加操作。
3. Managers 列表未发生变化。

### 非管理员尝试添加管理者 [负向]
步骤:
1. 以非管理员身份登录并访问目标项目设置页。
2. 定位到 Managers 区域，查看是否存在 Add User 按钮。

预期:
1. Add User 按钮未显示或为禁用状态。
2. 页面提示缺少管理员权限。
3. 无法执行添加操作。

### 添加空值或仅含空格的用户名 [负向]
步骤:
1. 以管理员身份进入项目设置 Managers 区，点击 Add User。
2. 留空搜索框或仅输入空格字符。
3. 点击确认添加。

预期:
1. 系统提示请输入有效用户名或邮箱。
2. 未添加任何用户到 Managers 列表。
3. 列表状态未发生变化。

### 添加新用户为管理者 [正向]
步骤:
1. 在项目 Settings 页面的 Managers 区域，点击 "Add User" 按钮。
2. 在弹出的 "Add Manager" 对话框中，搜索目标用户（或直接浏览列表）。
3. 点击目标用户条目。

预期:
1. 弹出 "Add Manager" 对话框，包含搜索框和用户列表。
2. 列表显示系统中所有可添加用户（含用户名、邮箱）。
3. 点击后对话框关闭，该用户出现在 Managers 列表中。
4. 该用户同时被添加到项目下的所有 boards 中（boardMemberships 同步）。

### 通过搜索快速定位用户 [替代]
步骤:
1. 点击 "Add User" 按钮。
2. 在搜索框中输入目标用户的用户名或邮箱关键字。
3. 在过滤后的列表中点击目标用户。

预期:
1. 搜索框实时过滤用户列表。
2. 仅显示匹配的用户条目。
3. 点击后成功添加该用户为管理者。

### 搜索不存在的用户 [边界]
步骤:
1. 点击 "Add User" 按钮。
2. 在搜索框中输入一个不存在的用户名（如 "nonexistent_user_xyz"）。

预期:
1. 用户列表变为空，无匹配结果显示。
2. 无报错弹窗，页面不崩溃。

### 点击已添加的管理者移除 [负向/扩展]
步骤:
1. 点击 "Add User" 按钮。
2. 在列表中点击一个已添加的用户（该用户条目旁有对勾/已添加标记）。
3. 在弹出的用户详情对话框中，点击 "Remove from project" 按钮。

预期:
1. 弹出用户详情对话框，显示用户名和邮箱。
2. 对话框内包含 "Remove from project" 按钮（而非再次添加）。
3. 点击后该用户从 Managers 列表中移除。

## 来源依据
- `docs/For_Users/project.md#Project`: "In addition, if you have administration rights to any of the projects, you can customize them in [project settings](./project-settings)."
- `依据通用经验`: 适用于用户搜索、重复添加、权限控制、空值校验等场景。
- `依据实测观察`: 点击 Add User 后弹出 Add Manager 对话框，包含搜索框和可滚动用户列表；添加用户后通过 WebSocket 创建 projectMembership 并同步 boardMemberships。
- `依据实测观察`: 已添加用户在列表右侧显示对勾图标，点击后弹出详情对话框并提供 Remove from project 按钮。

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 设置项目管理者（添加用户）_正向 | project | 1. 用户已登录且为目标项目管理员。 2. 目标项目已存在。 3. 系统中存在至少一位其他用户可供添加为管理者。 用户已登录且为项目管理者，并已进入该项目 Settings 页面。 | 1. 以管理员身份登录并进入目标项目的 Project Settings 页。<br>2. 定位到 Managers 区域。<br>3. 点击 Add User 按钮。<br>4. 在弹出的用户列表中选择目标用户。<br>5. 确认添加。<br>1. 进入项目设置 Managers 区，点击 Add User。<br>2. 在搜索输入框中输入目标用户的用户名或邮箱。<br>3. 从搜索结果中选择匹配用户。<br>4. 点击确认添加。<br>1. 在项目 Settings 页面的 Managers 区域，点击 "Add User" 按钮。<br>2. 在弹出的 "Add Manager" 对话框中，搜索目标用户（或直接浏览列表）。<br>3. 点击目标用户条目。<br>1. 点击 "Add User" 按钮。<br>2. 在搜索框中输入目标用户的用户名或邮箱关键字。<br>3. 在过滤后的列表中点击目标用户。 | 1. 目标用户出现在 Managers 列表中。<br>2. 该用户获得项目管理者权限，可访问并管理项目设置。<br>3. 其他管理员刷新页面后可在 Managers 列表中看到新增用户。<br>1. 搜索结果准确匹配输入的用户名/邮箱。<br>2. 添加成功后该用户出现在 Managers 列表中。<br>3. 搜索无结果时列表为空。<br>1. 弹出 "Add Manager" 对话框，包含搜索框和用户列表。<br>2. 列表显示系统中所有可添加用户（含用户名、邮箱）。<br>3. 点击后对话框关闭，该用户出现在 Managers 列表中。<br>4. 该用户同时被添加到项目下的所有 boards 中（boardMemberships 同步）。<br>1. 搜索框实时过滤用户列表。<br>2. 仅显示匹配的用户条目。<br>3. 点击后成功添加该用户为管理者。 | `docs/For_Users/project.md#Project`: "In addition, if you have administration rights to any of the projects, you can customize them in [project settings](./project-settings)."<br>`依据通用经验`: 适用于用户搜索、重复添加、权限控制、空值校验等场景。 |
| 设置项目管理者（添加用户）_反向 | project | 1. 用户已登录且为目标项目管理员。 2. 目标项目已存在。 3. 系统中存在至少一位其他用户可供添加为管理者。 用户已登录且为项目管理者，并已进入该项目 Settings 页面。 | 1. 进入项目设置 Managers 区。<br>2. 点击 Add User，选择一位已存在于 Managers 列表中的用户（若系统允许重复选择）。<br>3. 确认添加。<br>1. 进入项目设置 Managers 区，点击 Add User。<br>2. 在搜索框中输入不存在的用户名或邮箱。<br>3. 尝试确认添加。<br>1. 以非管理员身份登录并访问目标项目设置页。<br>2. 定位到 Managers 区域，查看是否存在 Add User 按钮。<br>1. 以管理员身份进入项目设置 Managers 区，点击 Add User。<br>2. 留空搜索框或仅输入空格字符。<br>3. 点击确认添加。<br>1. 点击 "Add User" 按钮。<br>2. 在搜索框中输入一个不存在的用户名（如 "nonexistent_user_xyz"）。 | 1. 系统提示该用户已是管理者，或不允许重复选择。<br>2. Managers 列表中无重复条目。<br>3. 列表状态保持正常。<br>1. 搜索无结果或提示用户不存在。<br>2. 无法完成添加操作。<br>3. Managers 列表未发生变化。<br>1. Add User 按钮未显示或为禁用状态。<br>2. 页面提示缺少管理员权限。<br>3. 无法执行添加操作。<br>1. 系统提示请输入有效用户名或邮箱。<br>2. 未添加任何用户到 Managers 列表。<br>3. 列表状态未发生变化。<br>1. 用户列表变为空，无匹配结果显示。<br>2. 无报错弹窗，页面不崩溃。 | `docs/For_Users/project.md#Project`: "In addition, if you have administration rights to any of the projects, you can customize them in [project settings](./project-settings)."<br>`依据通用经验`: 适用于用户搜索、重复添加、权限控制、空值校验等场景。 |
