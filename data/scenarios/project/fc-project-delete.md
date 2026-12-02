# 删除项目
by: case_designer, case_prospector
功能点编码: fc-project-delete

## 关联功能
- 编码: fc-project-delete
- 模块: 项目管理
- 依赖前置功能点: fu-project-create, fc-account-local-login, fu-sidebar-nav

## 前置条件
1. 用户已登录且为目标项目的管理员。
2. 目标项目已存在，且包含至少一个看板（用于验证级联删除）。
用户已登录且为项目管理者，并已进入该项目 Settings 页面。

## 用例列表

### 管理员从 Danger Zone 删除项目 [正向]
步骤:
1. 以管理员身份登录并进入目标项目的 Project Settings 页。
2. 滚动页面至 Danger Zone 区域。
3. 点击 Delete Project 按钮。
4. 在二次确认弹窗中阅读警告信息并点击确认。
5. 观察删除结果。

预期:
1. 页面弹出二次确认弹窗，弹窗中包含删除后果说明。
2. 项目删除成功，Dashboard 中该项目磁贴消失。
3. 侧边栏中该项目及下属看板不再显示。
4. 系统自动跳转至 Dashboard 页面。

### 通过侧边栏快捷菜单进入设置后删除项目 [替代]
步骤:
1. 在侧边栏中悬停目标项目名称，点击三点按钮。
2. 选择 Project Settings 进入设置页。
3. 滚动至 Danger Zone 区域，点击 Delete Project。
4. 在确认弹窗中点击确认。

预期:
1. 成功进入项目设置页。
2. 删除操作流程与正向场景一致，项目被成功删除。

### 删除包含大量看板与卡片的项目 [边界]
步骤:
1. 创建一个包含多个看板和大量卡片的测试项目。
2. 以管理员身份进入该项目设置页 Danger Zone。
3. 点击 Delete Project 并确认。

预期:
1. 二次确认弹窗正常弹出。
2. 删除操作在合理时间内完成，无请求超时。
3. 系统未出现崩溃或异常报错。
4. Dashboard 与侧边栏中该项目及全部下属数据均不可见。

### 取消删除操作 [负向]
步骤:
1. 以管理员身份进入项目设置页 Danger Zone。
2. 点击 Delete Project 按钮。
3. 在二次确认弹窗中点击取消或关闭按钮。

预期:
1. 确认弹窗关闭。
2. 项目未被删除，Dashboard 与侧边栏中该项目正常显示。
3. 项目下所有看板、卡片数据保持完整。

### 非管理员尝试删除项目 [负向]
步骤:
1. 以非管理员身份登录并访问目标项目设置页。
2. 滚动至 Danger Zone 区域查看是否存在 Delete Project 按钮。

预期:
1. Danger Zone 区域未显示，或 Delete Project 按钮不存在/禁用。
2. 页面提示缺少管理员权限。
3. 无法触发删除操作。

### 删除后通过 URL 访问已删除项目 [负向]
步骤:
1. 管理员删除目标项目。
2. 使用浏览器地址栏直接输入并访问原项目的设置页 URL。
3. 尝试通过历史记录访问该项目。

预期:
1. 页面返回 404 错误或无权访问提示。
2. 无法查看已删除项目的任何数据。
3. 未泄露已删除项目的敏感信息。

### 正常删除项目流程 [正向]
步骤:
1. 在项目 Settings 页面的 Danger Zone 区域，点击 "Delete Project" 按钮。
2. 在弹出的确认对话框中，点击 "Delete project" 按钮。

预期:
1. 弹出标题为 "Delete Project" 的确认对话框。
2. 对话框内显示提示 "Are you sure you want to delete this project?"。
3. 提供 "Delete project" 和 "Close" 两个按钮。
4. 确认后项目被删除，用户被重定向到 Dashboard。

### 取消删除操作 [边界]
步骤:
1. 点击 "Delete Project" 按钮。
2. 在确认对话框中点击 "Close" 关闭按钮。

预期:
1. 对话框关闭。
2. 页面保持在项目 Settings 页面，项目未被删除。

### 访问不存在项目的设置页 [负向]
步骤:
1. 直接在浏览器地址栏输入不存在的项目 settings URL（如 /projects/9999999999999999999/settings）。

预期:
1. 页面不显示设置内容。
2. 显示 "Project Not Found" 标题。

### 在确认对话框外点击遮罩层关闭 [边界]
步骤:
1. 点击 "Delete Project" 按钮弹出确认对话框。
2. 在对话框外的遮罩层区域点击。

预期:
1. 对话框关闭。
2. 项目未被删除。

## 来源依据
- `docs/For_Users/project.md#Project`: "In addition, if you have administration rights to any of the projects, you can customize them in [project settings](./project-settings)."
- `依据通用经验`: 适用于二次确认取消、权限控制、删除后 URL 访问等场景。
- `依据实测观察`: 点击 Delete Project 后弹出 "Delete Project" 确认对话框，包含 "Are you sure you want to delete this project?" 提示。
- `依据实测观察`: 访问 /projects/9999999999999999999/settings 显示 "Project Not Found"。

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 删除项目_正向 | project | 1. 用户已登录且为目标项目的管理员。 2. 目标项目已存在，且包含至少一个看板（用于验证级联删除）。 用户已登录且为项目管理者，并已进入该项目 Settings 页面。 | 1. 以管理员身份登录并进入目标项目的 Project Settings 页。<br>2. 滚动页面至 Danger Zone 区域。<br>3. 点击 Delete Project 按钮。<br>4. 在二次确认弹窗中阅读警告信息并点击确认。<br>5. 观察删除结果。<br>1. 在侧边栏中悬停目标项目名称，点击三点按钮。<br>2. 选择 Project Settings 进入设置页。<br>3. 滚动至 Danger Zone 区域，点击 Delete Project。<br>4. 在确认弹窗中点击确认。<br>1. 在项目 Settings 页面的 Danger Zone 区域，点击 "Delete Project" 按钮。<br>2. 在弹出的确认对话框中，点击 "Delete project" 按钮。 | 1. 页面弹出二次确认弹窗，弹窗中包含删除后果说明。<br>2. 项目删除成功，Dashboard 中该项目磁贴消失。<br>3. 侧边栏中该项目及下属看板不再显示。<br>4. 系统自动跳转至 Dashboard 页面。<br>1. 成功进入项目设置页。<br>2. 删除操作流程与正向场景一致，项目被成功删除。<br>1. 弹出标题为 "Delete Project" 的确认对话框。<br>2. 对话框内显示提示 "Are you sure you want to delete this project?"。<br>3. 提供 "Delete project" 和 "Close" 两个按钮。<br>4. 确认后项目被删除，用户被重定向到 Dashboard。 | `docs/For_Users/project.md#Project`: "In addition, if you have administration rights to any of the projects, you can customize them in [project settings](./project-settings)."<br>`依据通用经验`: 适用于二次确认取消、权限控制、删除后 URL 访问等场景。 |
| 删除项目_反向 | project | 1. 用户已登录且为目标项目的管理员。 2. 目标项目已存在，且包含至少一个看板（用于验证级联删除）。 用户已登录且为项目管理者，并已进入该项目 Settings 页面。 | 1. 创建一个包含多个看板和大量卡片的测试项目。<br>2. 以管理员身份进入该项目设置页 Danger Zone。<br>3. 点击 Delete Project 并确认。<br>1. 以管理员身份进入项目设置页 Danger Zone。<br>2. 点击 Delete Project 按钮。<br>3. 在二次确认弹窗中点击取消或关闭按钮。<br>1. 以非管理员身份登录并访问目标项目设置页。<br>2. 滚动至 Danger Zone 区域查看是否存在 Delete Project 按钮。<br>1. 管理员删除目标项目。<br>2. 使用浏览器地址栏直接输入并访问原项目的设置页 URL。<br>3. 尝试通过历史记录访问该项目。<br>1. 点击 "Delete Project" 按钮。<br>2. 在确认对话框中点击 "Close" 关闭按钮。<br>1. 直接在浏览器地址栏输入不存在的项目 settings URL（如 /projects/9999999999999999999/settings）。<br>1. 点击 "Delete Project" 按钮弹出确认对话框。<br>2. 在对话框外的遮罩层区域点击。 | 1. 二次确认弹窗正常弹出。<br>2. 删除操作在合理时间内完成，无请求超时。<br>3. 系统未出现崩溃或异常报错。<br>4. Dashboard 与侧边栏中该项目及全部下属数据均不可见。<br>1. 确认弹窗关闭。<br>2. 项目未被删除，Dashboard 与侧边栏中该项目正常显示。<br>3. 项目下所有看板、卡片数据保持完整。<br>1. Danger Zone 区域未显示，或 Delete Project 按钮不存在/禁用。<br>2. 页面提示缺少管理员权限。<br>3. 无法触发删除操作。<br>1. 页面返回 404 错误或无权访问提示。<br>2. 无法查看已删除项目的任何数据。<br>3. 未泄露已删除项目的敏感信息。<br>1. 对话框关闭。<br>2. 页面保持在项目 Settings 页面，项目未被删除。<br>1. 页面不显示设置内容。<br>2. 显示 "Project Not Found" 标题。<br>1. 对话框关闭。<br>2. 项目未被删除。 | `docs/For_Users/project.md#Project`: "In addition, if you have administration rights to any of the projects, you can customize them in [project settings](./project-settings)."<br>`依据通用经验`: 适用于二次确认取消、权限控制、删除后 URL 访问等场景。 |
