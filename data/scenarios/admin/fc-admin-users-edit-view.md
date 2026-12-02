# 编辑用户列表视图配置
by: case_designer, case_prospector
功能点编码: fc-admin-users-edit-view

## 关联功能
- 编码: fc-admin-users-edit-view
- 模块: 实例管理
- 依赖前置功能点: fc-admin-users-list

## 前置条件
1. 当前用户已以管理员身份登录系统。
2. 已成功导航至 "Settings: Users" 页面（/settings/users）。
3. 用户列表表格已加载并显示默认列。
管理员已登录并进入 /settings/users 页面。

## 用例列表

### 选择显示特定列 [正向]
步骤:
1. 点击表格右上角的 "Edit List View" 按钮。
2. 在弹出的配置菜单中点击 "Select Columns"。
3. 在列选择对话框中，勾选部分当前未显示的列（如 "GitHub Username"、"Microsoft Email"）。
4. 取消勾选部分当前已显示的列（如 "User Account Notifications"）。
5. 确认后返回列表页面。

预期:
1. "Edit List View" 菜单正确弹出，包含 Select Columns、Adjust Columns to Fit Content、Adjust Columns to Fit Screen、Reset Column Visibility、Reset Column Sorting 等选项。
2. "Select Columns" 对话框列出全部约 16 项可选列：User Account Notifications、User Avatar、Name、Username、Admin、Email、Email Verification、Google Email、GitHub Username、Microsoft Email、OIDC Email、Last login、Created At、Created By、Updated At、Updated By。
3. 保存或确认后，列表实时刷新，仅显示被选中的列。

### 列宽适应屏幕 [替代]
步骤:
1. 点击 "Edit List View" 按钮。
2. 观察 "Adjust Columns to Fit Screen" 选项是否默认勾选。
3. 若未勾选则手动勾选，若已勾选则保持不变。

预期:
1. 该选项默认处于勾选状态。
2. 列表列宽根据当前浏览器可视区域自动调整，无水平滚动条或滚动条最小化。

### 重置列可见性与排序 [替代]
步骤:
1. 通过 "Select Columns" 修改当前显示列。
2. 点击 "Edit List View"，选择 "Reset Column Visibility"。
3. 再次打开菜单，选择 "Reset Column Sorting"。

预期:
1. "Reset Column Visibility" 执行后，列表恢复到默认的列显示配置。
2. "Reset Column Sorting" 执行后，列表恢复到默认的排序规则（如有）。

### 取消列选择不保存 [边界]
步骤:
1. 打开 "Select Columns" 对话框。
2. 改变若干列的勾选状态。
3. 点击 "Back" 或直接关闭对话框，不点击确认/保存。

预期:
1. 对话框关闭，列表列显示保持修改前的状态，未应用临时的勾选变更。

### 非管理员用户尝试编辑视图 [负向]
步骤:
1. 以普通用户身份登录系统。
2. 尝试直接访问 /settings/users 或在界面上寻找 "Edit List View" 按钮。

预期:
1. 普通用户无法访问该页面，或被重定向到无权访问提示页。
2. 界面上不存在 "Edit List View" 按钮。

### 通过 Select Columns 调整显示列 [正向]
步骤:
1. 点击表格右上角的 "Edit List View" 按钮（Settings 图标）。
2. 在弹出的菜单中选择 "Select Columns"。
3. 在列选择对话框中取消勾选若干列（如 "Google Email"）。
4. 点击 "Back" 返回列表。

预期:
1. "Edit List View" 菜单弹出，包含 Select Columns、Adjust Columns to Fit Content、Adjust Columns to Fit Screen、Reset Column Visibility、Reset Column Sorting 等选项。
2. "Select Columns" 对话框列出所有可显示/隐藏的列（共约 16 项，如 User Account Notifications、User Avatar、Name、Username、Admin、Email、Email Verification、Google Email、GitHub Username、Microsoft Email、OIDC Email、Last login、Created At、Created By、Updated At、Updated By）。
3. 取消勾选后点击 Back，列表中对应列被隐藏。
4. 再次进入 Select Columns，上次取消勾选的列仍保持未勾选状态。

### 调整列宽自适应屏幕 [替代]
步骤:
1. 点击表格右上角的 "Edit List View" 按钮。
2. 在弹出的菜单中勾选 "Adjust Columns to Fit Screen"。

预期:
1. 列表列宽自动调整以适应屏幕宽度。
2. 该选项默认已被勾选。

### 重置列可见性 [边界]
步骤:
1. 在 "Select Columns" 中取消勾选若干列。
2. 点击 "Edit List View" 按钮，选择 "Reset Column Visibility"。

预期:
1. 列表恢复为默认列显示状态，所有默认列重新可见。

### 全部取消勾选所有列 [负向]
步骤:
1. 进入 "Select Columns" 对话框。
2. 取消勾选所有列。
3. 点击 "Back" 返回列表。

预期:
1. 返回后列表区域为空或显示提示信息（如 "No columns selected"），或系统阻止全部取消勾选。

## 来源依据
- `依据通用经验`: 列表视图配置场景基于通用表格组件设计模式补充。KG 中未提供具体文档来源，docs/For_Users/settings.md 未覆盖实例管理功能。
- `依据通用经验`: 列选择、重置、取消操作属于通用交互规则。
- `依据实测观察`: 在 /settings/users 页面实测发现，Edit List View 菜单包含 Select Columns、Adjust Columns to Fit Content、Adjust Columns to Fit Screen、Reset Column Visibility、Reset Column Sorting 等选项。Select Columns 对话框列出约 16 项可勾选列。Adjust Columns to Fit Screen 默认被勾选。

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 编辑用户列表视图配置_正向 | admin | 1. 当前用户已以管理员身份登录系统。 2. 已成功导航至 "Settings: Users" 页面（/settings/users）。 3. 用户列表表格已加载并显示默认列。 管理员已登录并进入 /settings/users 页面。 | 1. 点击表格右上角的 "Edit List View" 按钮。<br>2. 在弹出的配置菜单中点击 "Select Columns"。<br>3. 在列选择对话框中，勾选部分当前未显示的列（如 "GitHub Username"、"Microsoft Email"）。<br>4. 取消勾选部分当前已显示的列（如 "User Account Notifications"）。<br>5. 确认后返回列表页面。<br>1. 点击 "Edit List View" 按钮。<br>2. 观察 "Adjust Columns to Fit Screen" 选项是否默认勾选。<br>3. 若未勾选则手动勾选，若已勾选则保持不变。<br>1. 通过 "Select Columns" 修改当前显示列。<br>2. 点击 "Edit List View"，选择 "Reset Column Visibility"。<br>3. 再次打开菜单，选择 "Reset Column Sorting"。<br>1. 点击表格右上角的 "Edit List View" 按钮（Settings 图标）。<br>2. 在弹出的菜单中选择 "Select Columns"。<br>3. 在列选择对话框中取消勾选若干列（如 "Google Email"）。<br>4. 点击 "Back" 返回列表。<br>1. 点击表格右上角的 "Edit List View" 按钮。<br>2. 在弹出的菜单中勾选 "Adjust Columns to Fit Screen"。 | 1. "Edit List View" 菜单正确弹出，包含 Select Columns、Adjust Columns to Fit Content、Adjust Columns to Fit Screen、Reset Column Visibility、Reset Column Sorting 等选项。<br>2. "Select Columns" 对话框列出全部约 16 项可选列：User Account Notifications、User Avatar、Name、Username、Admin、Email、Email Verification、Google Email、GitHub Username、Microsoft Email、OIDC Email、Last login、Created At、Created By、Updated At、Updated By。<br>3. 保存或确认后，列表实时刷新，仅显示被选中的列。<br>1. 该选项默认处于勾选状态。<br>2. 列表列宽根据当前浏览器可视区域自动调整，无水平滚动条或滚动条最小化。<br>1. "Reset Column Visibility" 执行后，列表恢复到默认的列显示配置。<br>2. "Reset Column Sorting" 执行后，列表恢复到默认的排序规则（如有）。<br>1. "Edit List View" 菜单弹出，包含 Select Columns、Adjust Columns to Fit Content、Adjust Columns to Fit Screen、Reset Column Visibility、Reset Column Sorting 等选项。<br>2. "Select Columns" 对话框列出所有可显示/隐藏的列（共约 16 项，如 User Account Notifications、User Avatar、Name、Username、Admin、Email、Email Verification、Google Email、GitHub Username、Microsoft Email、OIDC Email、Last login、Created At、Created By、Updated At、Updated By）。<br>3. 取消勾选后点击 Back，列表中对应列被隐藏。<br>4. 再次进入 Select Columns，上次取消勾选的列仍保持未勾选状态。<br>1. 列表列宽自动调整以适应屏幕宽度。<br>2. 该选项默认已被勾选。 | `依据通用经验`: 列表视图配置场景基于通用表格组件设计模式补充。KG 中未提供具体文档来源，docs/For_Users/settings.md 未覆盖实例管理功能。<br>`依据通用经验`: 列表视图配置场景基于通用表格组件设计模式补充。KG 中未提供具体文档来源，docs/For_Users/settings.md 未覆盖实例管理功能。<br>`依据通用经验`: 列选择、重置、取消操作属于通用交互规则。 |
| 编辑用户列表视图配置_反向 | admin | 1. 当前用户已以管理员身份登录系统。 2. 已成功导航至 "Settings: Users" 页面（/settings/users）。 3. 用户列表表格已加载并显示默认列。 管理员已登录并进入 /settings/users 页面。 | 1. 打开 "Select Columns" 对话框。<br>2. 改变若干列的勾选状态。<br>3. 点击 "Back" 或直接关闭对话框，不点击确认/保存。<br>1. 以普通用户身份登录系统。<br>2. 尝试直接访问 /settings/users 或在界面上寻找 "Edit List View" 按钮。<br>1. 在 "Select Columns" 中取消勾选若干列。<br>2. 点击 "Edit List View" 按钮，选择 "Reset Column Visibility"。<br>1. 进入 "Select Columns" 对话框。<br>2. 取消勾选所有列。<br>3. 点击 "Back" 返回列表。 | 1. 对话框关闭，列表列显示保持修改前的状态，未应用临时的勾选变更。<br>1. 普通用户无法访问该页面，或被重定向到无权访问提示页。<br>2. 界面上不存在 "Edit List View" 按钮。<br>1. 列表恢复为默认列显示状态，所有默认列重新可见。<br>1. 返回后列表区域为空或显示提示信息（如 "No columns selected"），或系统阻止全部取消勾选。 | `依据通用经验`: 列表视图配置场景基于通用表格组件设计模式补充。KG 中未提供具体文档来源，docs/For_Users/settings.md 未覆盖实例管理功能。<br>`依据通用经验`: 列表视图配置场景基于通用表格组件设计模式补充。KG 中未提供具体文档来源，docs/For_Users/settings.md 未覆盖实例管理功能。<br>`依据通用经验`: 列选择、重置、取消操作属于通用交互规则。 |
