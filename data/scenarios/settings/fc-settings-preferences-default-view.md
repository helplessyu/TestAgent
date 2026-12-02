# 设置默认看板视图
by: case_designer, case_prospector
功能点编码: fc-settings-preferences-default-view

## 关联功能
- 编码: fc-settings-preferences-default-view
- 模块: settings
- 依赖前置功能点: fc-account-local-login

## 前置条件
用户已登录系统并已进入 Settings > Preferences 页面。
用户已登录系统，位于 Preferences 设置页面。

## 用例列表

### 主流程 - 设置默认视图为 Board [正向]
步骤:
1. 用户点击顶部用户头像下拉菜单中的 Settings
2. 在左侧边栏点击 Preferences 进入 Preferences 页面
3. 在 Default View 下拉框中选择 Board
4. 保存或等待自动保存
5. 重新进入看板验证默认视图

预期:
1. 进入 Preferences 设置页
2. Default View 下拉框包含 Board、List 选项
3. 选择 Board 后设置保存成功
4. 再次打开看板时默认以 Board 视图展示

### 设置默认视图为 List [正向]
步骤:
1. 用户在 Preferences 页面 Default View 下拉框中选择 List
2. 保存并重新进入看板

预期:
1. 选择 List 后保存成功
2. 再次打开看板时默认以 List 视图展示

### 直接 URL 访问后修改 [替代]
步骤:
1. 用户直接访问 /settings/preferences
2. 修改 Default View 选项并保存

预期:
1. 直接进入 Preferences 页
2. 修改后默认视图生效

### 切换多次后验证持久化 [边界]
步骤:
1. 用户在 Default View 中反复切换 Board 与 List 多次
2. 最终选择 Board
3. 刷新页面并重新进入看板

预期:
1. 每次切换均正确保存
2. 页面刷新后最终选择仍为 Board
3. 看板入口默认视图与最终选择一致

### 未登录访问 [负向]
步骤:
1. 未登录用户直接访问 /settings/preferences

预期:
1. 页面被重定向至登录页

### 将默认视图从 Board 切换为 List [正向]
步骤:
1. 进入 Settings > Preferences 页面
2. 定位到 Default View 行
3. 点击当前值为 "Board" 的下拉框
4. 在弹出的选项中选择 "List"

预期:
1. Preferences 页面正确加载，Default View 行显示当前值 "Board"
2. 下拉框弹出并展示可选值：Board、List
3. 选择 List 后，Current Value 列更新为 "List"
4. 再次打开看板时，默认以 List 视图呈现

### 将默认视图从 List 切换回 Board [正向]
步骤:
1. 当前默认视图已设为 List
2. 进入 Preferences 页面，点击 Default View 下拉框
3. 选择 "Board"

预期:
1. Current Value 更新为 "Board"
2. 再次打开看板时默认以 Board（看板）视图呈现

### 下拉框选项边界检查 [边界]
步骤:
1. 点击 Default View 下拉框
2. 观察可选选项

预期:
1. 下拉框仅包含预定义选项（Board、List），不存在非法或空选项

### 未登录直接修改偏好设置 [负向]
步骤:
1. 未登录状态下直接访问 /settings/preferences
2. 尝试修改 Default View

预期:
1. 页面重定向至登录页，未授权用户无法修改偏好设置

## 来源依据
- `docs/For_Users/settings.md#Preferences`: "In the preferences section you can choose the language in which you will see 4ga Boards."
- `依据通用经验`: 多次切换配置后应持久化最后一次有效选择
- `依据实测观察`: Preferences 页面 Default View 行为下拉选择控件，当前值为 Board，可选值包含 List，修改后自动生效

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 设置默认看板视图_正向 | settings | 用户已登录系统并已进入 Settings ＞ Preferences 页面。 用户已登录系统，位于 Preferences 设置页面。 | 1. 用户点击顶部用户头像下拉菜单中的 Settings<br>2. 在左侧边栏点击 Preferences 进入 Preferences 页面<br>3. 在 Default View 下拉框中选择 Board<br>4. 保存或等待自动保存<br>5. 重新进入看板验证默认视图<br>1. 用户在 Preferences 页面 Default View 下拉框中选择 List<br>2. 保存并重新进入看板<br>1. 用户直接访问 /settings/preferences<br>2. 修改 Default View 选项并保存<br>1. 进入 Settings ＞ Preferences 页面<br>2. 定位到 Default View 行<br>3. 点击当前值为 "Board" 的下拉框<br>4. 在弹出的选项中选择 "List"<br>1. 当前默认视图已设为 List<br>2. 进入 Preferences 页面，点击 Default View 下拉框<br>3. 选择 "Board" | 1. 进入 Preferences 设置页<br>2. Default View 下拉框包含 Board、List 选项<br>3. 选择 Board 后设置保存成功<br>4. 再次打开看板时默认以 Board 视图展示<br>1. 选择 List 后保存成功<br>2. 再次打开看板时默认以 List 视图展示<br>1. 直接进入 Preferences 页<br>2. 修改后默认视图生效<br>1. Preferences 页面正确加载，Default View 行显示当前值 "Board"<br>2. 下拉框弹出并展示可选值：Board、List<br>3. 选择 List 后，Current Value 列更新为 "List"<br>4. 再次打开看板时，默认以 List 视图呈现<br>1. Current Value 更新为 "Board"<br>2. 再次打开看板时默认以 Board（看板）视图呈现 | `docs/For_Users/settings.md#Preferences`: "In the preferences section you can choose the language in which you will see 4ga Boards."<br>`依据通用经验`: 多次切换配置后应持久化最后一次有效选择 |
| 设置默认看板视图_反向 | settings | 用户已登录系统并已进入 Settings ＞ Preferences 页面。 用户已登录系统，位于 Preferences 设置页面。 | 1. 用户在 Default View 中反复切换 Board 与 List 多次<br>2. 最终选择 Board<br>3. 刷新页面并重新进入看板<br>1. 未登录用户直接访问 /settings/preferences<br>1. 点击 Default View 下拉框<br>2. 观察可选选项<br>1. 未登录状态下直接访问 /settings/preferences<br>2. 尝试修改 Default View | 1. 每次切换均正确保存<br>2. 页面刷新后最终选择仍为 Board<br>3. 看板入口默认视图与最终选择一致<br>1. 页面被重定向至登录页<br>1. 下拉框仅包含预定义选项（Board、List），不存在非法或空选项<br>1. 页面重定向至登录页，未授权用户无法修改偏好设置 | `docs/For_Users/settings.md#Preferences`: "In the preferences section you can choose the language in which you will see 4ga Boards."<br>`依据通用经验`: 多次切换配置后应持久化最后一次有效选择 |
