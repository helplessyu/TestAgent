# 列表视图样式
by: case_designer, case_prospector
功能点编码: fc-settings-preferences-list-view-style

## 关联功能
- 编码: fc-settings-preferences-list-view-style
- 模块: settings
- 依赖前置功能点: fc-account-local-login

## 前置条件
- 用户已登录系统并访问 /settings/preferences 页面
用户已登录系统，位于 Preferences 设置页面，存在可切换列表视图的看板。

## 用例列表

### 主流程 - 切换列表视图样式 [正向]
步骤:
1. 用户点击顶部用户头像下拉菜单中的 Settings
2. 在左侧边栏点击 Preferences 进入 Preferences 页面
3. 在 List View Style 下拉框中选择一个样式
4. 保存或等待自动保存
5. 进入看板并切换到 List 视图验证样式变化

预期:
1. 进入 Preferences 设置页
2. List View Style 下拉框展示可选样式
3. 选择后保存成功
4. 看板 List 视图呈现所选样式

### 直接 URL 访问后修改 [替代]
步骤:
1. 用户直接访问 /settings/preferences
2. 修改 List View Style 并保存

预期:
1. 直接进入 Preferences 页
2. 样式修改生效，List 视图更新

### 选择首末项并持久化 [边界]
步骤:
1. 用户在 List View Style 中选择首项保存
2. 刷新页面验证
3. 再选择末项保存
4. 刷新页面验证

预期:
1. 首项与末项均正常保存
2. 刷新后选中项保持不变

### 未登录访问 [负向]
步骤:
1. 未登录用户直接访问 /settings/preferences

预期:
1. 页面被重定向至登录页

### 切换列表视图样式为 Default [正向]
步骤:
1. 在 List View Style 下拉选择 Default

预期:
1. 下拉框显示 Default
2. 设置即时保存（WebSocket patch 请求发送）
3. Current Value 列更新为 Default

### 切换列表视图样式为 Compact [正向]
步骤:
1. 在 List View Style 下拉选择 Compact

预期:
1. 下拉框显示 Compact
2. 设置即时保存
3. Current Value 列更新为 Compact

### 快速连续切换选项 [边界]
步骤:
1. 在 List View Style 下拉中快速切换 Default -> Compact -> Default

预期:
1. 最终显示最后一次选择的值
2. 最后一次选择通过 WebSocket 发送 patch 请求
3. 无冲突提示

### 未登录访问设置页面 [负向]
步骤:
1. 未登录状态下直接访问 /settings/preferences

预期:
1. 页面重定向至登录页面
2. 无法查看或修改列表视图样式

## 来源依据
- `docs/For_Users/settings.md#Preferences`: "In the preferences section you can choose the language in which you will see 4ga Boards."
- `依据通用经验`: 列表样式偏好应在 List 视图下即时生效并持久化
- `依据实测观察`: List View Style 下拉包含 Default / Compact 两个选项，切换即时生效

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 列表视图样式_正向 | settings | - 用户已登录系统并访问 /settings/preferences 页面 用户已登录系统，位于 Preferences 设置页面，存在可切换列表视图的看板。 | 1. 用户点击顶部用户头像下拉菜单中的 Settings<br>2. 在左侧边栏点击 Preferences 进入 Preferences 页面<br>3. 在 List View Style 下拉框中选择一个样式<br>4. 保存或等待自动保存<br>5. 进入看板并切换到 List 视图验证样式变化<br>1. 用户直接访问 /settings/preferences<br>2. 修改 List View Style 并保存<br>1. 在 List View Style 下拉选择 Default<br>1. 在 List View Style 下拉选择 Compact | 1. 进入 Preferences 设置页<br>2. List View Style 下拉框展示可选样式<br>3. 选择后保存成功<br>4. 看板 List 视图呈现所选样式<br>1. 直接进入 Preferences 页<br>2. 样式修改生效，List 视图更新<br>1. 下拉框显示 Default<br>2. 设置即时保存（WebSocket patch 请求发送）<br>3. Current Value 列更新为 Default<br>1. 下拉框显示 Compact<br>2. 设置即时保存<br>3. Current Value 列更新为 Compact | `docs/For_Users/settings.md#Preferences`: "In the preferences section you can choose the language in which you will see 4ga Boards."<br>`依据通用经验`: 列表样式偏好应在 List 视图下即时生效并持久化 |
| 列表视图样式_反向 | settings | - 用户已登录系统并访问 /settings/preferences 页面 用户已登录系统，位于 Preferences 设置页面，存在可切换列表视图的看板。 | 1. 用户在 List View Style 中选择首项保存<br>2. 刷新页面验证<br>3. 再选择末项保存<br>4. 刷新页面验证<br>1. 未登录用户直接访问 /settings/preferences<br>1. 在 List View Style 下拉中快速切换 Default -＞ Compact -＞ Default<br>1. 未登录状态下直接访问 /settings/preferences | 1. 首项与末项均正常保存<br>2. 刷新后选中项保持不变<br>1. 页面被重定向至登录页<br>1. 最终显示最后一次选择的值<br>2. 最后一次选择通过 WebSocket 发送 patch 请求<br>3. 无冲突提示<br>1. 页面重定向至登录页面<br>2. 无法查看或修改列表视图样式 | `docs/For_Users/settings.md#Preferences`: "In the preferences section you can choose the language in which you will see 4ga Boards."<br>`依据通用经验`: 列表样式偏好应在 List 视图下即时生效并持久化 |
