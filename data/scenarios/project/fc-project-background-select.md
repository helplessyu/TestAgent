# 选择项目背景色
by: case_designer, case_prospector
功能点编码: fc-project-background-select

## 关联功能
- 编码: fc-project-background-select
- 模块: 项目管理
- 依赖前置功能点: fu-project-create, fc-account-local-login, fu-sidebar-nav

## 前置条件
1. 用户已成功登录系统且具备目标项目的管理员权限。
2. 目标项目已存在，且用户可正常访问该项目设置页。
用户已登录且至少拥有一个可管理项目，并已进入该项目 Settings 页面。

## 用例列表

### 从项目设置页选择预设背景色 [正向]
步骤:
1. 以项目管理员身份登录系统。
2. 进入目标项目的 Project Settings 页。
3. 定位到页面中的 Background 区域。
4. 点击目标预设颜色按钮。

预期:
1. 颜色按钮呈现选中状态（如高亮或勾选标识）。
2. 项目背景色立即变更为所选颜色。
3. 返回项目看板页，背景色已同步更新。

### 通过侧边栏快捷菜单进入项目设置后选择背景色 [替代]
步骤:
1. 在侧边栏中鼠标悬停目标项目名称。
2. 点击项目名称旁出现的三点按钮。
3. 在快捷菜单中选择 Project Settings。
4. 在 Background 区域点击颜色按钮。

预期:
1. 成功跳转至项目设置页，Background 区可见且可交互。
2. 点击颜色按钮后背景色变更生效。
3. 项目下所有看板页背景色一致更新。

### 在项目包含多个看板时切换背景色 [边界]
步骤:
1. 确保目标项目下已创建多个看板。
2. 进入项目设置页 Background 区。
3. 将当前背景色切换为另一种预设颜色。
4. 依次打开项目下的各个看板页面查看。

预期:
1. 所有看板页面背景色一致变更为新选颜色。
2. 设置页中选中状态正确显示，无闪烁或延迟。

### 非管理员用户尝试修改项目背景色 [负向]
步骤:
1. 以仅具备普通成员权限（非管理员）的用户身份登录。
2. 尝试通过 URL 或直接访问目标项目的设置页。
3. 定位到 Background 区域并尝试点击颜色按钮。

预期:
1. Background 设置区未显示，或颜色按钮为禁用状态。
2. 页面提示缺少管理员权限，或无编辑入口。
3. 无法修改项目背景色。

### 在网络异常时点击颜色按钮 [负向]
步骤:
1. 以管理员身份进入项目设置 Background 区。
2. 断开网络连接或模拟网络超时。
3. 点击颜色按钮（若系统需手动保存则随后点击保存）。

预期:
1. 页面提示保存失败或网络异常。
2. 项目背景色保持原状，未发生变更。
3. 无异常报错或页面崩溃。

### 两位管理员同时修改背景色 [负向]
步骤:
1. 管理员 A 和管理员 B 同时打开同一项目的设置页。
2. 管理员 A 选择颜色 X 并保存。
3. 管理员 B 在相同页面选择颜色 Y 并保存。

预期:
1. 最终项目背景色为最后一次有效保存操作的结果（颜色 Y）。
2. 系统未出现数据冲突或报错。
3. 任一管理员刷新页面后看到的结果一致。

### 点击预设颜色即时生效 [正向]
步骤:
1. 在项目 Settings 页面的 Background 区域，点击任意预设颜色按钮。

预期:
1. 被选中的颜色按钮呈现高亮/激活状态。
2. 项目背景即时更新为对应颜色（通过 WebSocket patch 请求实时同步）。
3. 页面标题栏、侧边栏等项目关联区域的背景色同步变更。
4. 出现 "Remove background" 按钮。

### 切换不同背景色 [正向]
步骤:
1. 在 Background 区域先点击颜色 A。
2. 再点击颜色 B。

预期:
1. 颜色 A 的激活状态取消，颜色 B 呈现激活状态。
2. 项目背景即时切换为颜色 B，无页面刷新。

### 从项目详情页快捷进入后设置背景色 [替代]
步骤:
1. 从 Dashboard 进入项目详情页 (/projects/:id)。
2. 点击 "Project Settings" 链接进入设置页。
3. 点击任意预设颜色按钮。

预期:
1. 成功进入项目 Settings 页面。
2. 背景色切换即时生效，与从侧边栏 Edit Project 进入的效果一致。

### 移除背景后重新选择 [边界]
步骤:
1. 先设置一个背景色，使 "Remove background" 按钮可见。
2. 点击 "Remove background"。
3. 再次点击任意预设颜色按钮。

预期:
1. 背景被成功移除（background 为 null）。
2. "Remove background" 按钮消失。
3. 再次选择颜色后背景即时恢复，"Remove background" 按钮重新出现。

## 来源依据
- `docs/For_Users/project.md#Project`: "In addition, if you have administration rights to any of the projects, you can customize them in [project settings](./project-settings)."
- `依据通用经验`: 适用于预设颜色选择、网络异常、并发修改等场景。
- `依据实测观察`: 在 Background 区域点击颜色按钮后通过 WebSocket 发送 patch 请求，背景即时生效。

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 选择项目背景色_正向 | project | 1. 用户已成功登录系统且具备目标项目的管理员权限。 2. 目标项目已存在，且用户可正常访问该项目设置页。 用户已登录且至少拥有一个可管理项目，并已进入该项目 Settings 页面。 | 1. 以项目管理员身份登录系统。<br>2. 进入目标项目的 Project Settings 页。<br>3. 定位到页面中的 Background 区域。<br>4. 点击目标预设颜色按钮。<br>1. 在侧边栏中鼠标悬停目标项目名称。<br>2. 点击项目名称旁出现的三点按钮。<br>3. 在快捷菜单中选择 Project Settings。<br>4. 在 Background 区域点击颜色按钮。<br>1. 在项目 Settings 页面的 Background 区域，点击任意预设颜色按钮。<br>1. 在 Background 区域先点击颜色 A。<br>2. 再点击颜色 B。<br>1. 从 Dashboard 进入项目详情页 (/projects/:id)。<br>2. 点击 "Project Settings" 链接进入设置页。<br>3. 点击任意预设颜色按钮。 | 1. 颜色按钮呈现选中状态（如高亮或勾选标识）。<br>2. 项目背景色立即变更为所选颜色。<br>3. 返回项目看板页，背景色已同步更新。<br>1. 成功跳转至项目设置页，Background 区可见且可交互。<br>2. 点击颜色按钮后背景色变更生效。<br>3. 项目下所有看板页背景色一致更新。<br>1. 被选中的颜色按钮呈现高亮/激活状态。<br>2. 项目背景即时更新为对应颜色（通过 WebSocket patch 请求实时同步）。<br>3. 页面标题栏、侧边栏等项目关联区域的背景色同步变更。<br>4. 出现 "Remove background" 按钮。<br>1. 颜色 A 的激活状态取消，颜色 B 呈现激活状态。<br>2. 项目背景即时切换为颜色 B，无页面刷新。<br>1. 成功进入项目 Settings 页面。<br>2. 背景色切换即时生效，与从侧边栏 Edit Project 进入的效果一致。 | `docs/For_Users/project.md#Project`: "In addition, if you have administration rights to any of the projects, you can customize them in [project settings](./project-settings)."<br>`依据通用经验`: 适用于预设颜色选择、网络异常、并发修改等场景。 |
| 选择项目背景色_反向 | project | 1. 用户已成功登录系统且具备目标项目的管理员权限。 2. 目标项目已存在，且用户可正常访问该项目设置页。 用户已登录且至少拥有一个可管理项目，并已进入该项目 Settings 页面。 | 1. 确保目标项目下已创建多个看板。<br>2. 进入项目设置页 Background 区。<br>3. 将当前背景色切换为另一种预设颜色。<br>4. 依次打开项目下的各个看板页面查看。<br>1. 以仅具备普通成员权限（非管理员）的用户身份登录。<br>2. 尝试通过 URL 或直接访问目标项目的设置页。<br>3. 定位到 Background 区域并尝试点击颜色按钮。<br>1. 以管理员身份进入项目设置 Background 区。<br>2. 断开网络连接或模拟网络超时。<br>3. 点击颜色按钮（若系统需手动保存则随后点击保存）。<br>1. 管理员 A 和管理员 B 同时打开同一项目的设置页。<br>2. 管理员 A 选择颜色 X 并保存。<br>3. 管理员 B 在相同页面选择颜色 Y 并保存。<br>1. 先设置一个背景色，使 "Remove background" 按钮可见。<br>2. 点击 "Remove background"。<br>3. 再次点击任意预设颜色按钮。 | 1. 所有看板页面背景色一致变更为新选颜色。<br>2. 设置页中选中状态正确显示，无闪烁或延迟。<br>1. Background 设置区未显示，或颜色按钮为禁用状态。<br>2. 页面提示缺少管理员权限，或无编辑入口。<br>3. 无法修改项目背景色。<br>1. 页面提示保存失败或网络异常。<br>2. 项目背景色保持原状，未发生变更。<br>3. 无异常报错或页面崩溃。<br>1. 最终项目背景色为最后一次有效保存操作的结果（颜色 Y）。<br>2. 系统未出现数据冲突或报错。<br>3. 任一管理员刷新页面后看到的结果一致。<br>1. 背景被成功移除（background 为 null）。<br>2. "Remove background" 按钮消失。<br>3. 再次选择颜色后背景即时恢复，"Remove background" 按钮重新出现。 | `docs/For_Users/project.md#Project`: "In addition, if you have administration rights to any of the projects, you can customize them in [project settings](./project-settings)."<br>`依据通用经验`: 适用于预设颜色选择、网络异常、并发修改等场景。 |
