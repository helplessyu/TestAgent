# 用户设置样式
by: case_designer, case_prospector
功能点编码: fc-settings-preferences-users-settings-style

## 关联功能
- 编码: fc-settings-preferences-users-settings-style
- 模块: settings
- 依赖前置功能点: fc-account-local-login

## 前置条件
- 用户已登录系统并访问 /settings/preferences 页面
用户已登录系统，位于 Preferences 设置页面。

## 用例列表

### 主流程 - 切换用户设置样式 [正向]
步骤:
1. 用户点击顶部用户头像下拉菜单中的 Settings
2. 在左侧边栏点击 Preferences 进入 Preferences 页面
3. 在 Users Settings Style 下拉框中选择一个样式
4. 保存或等待自动保存
5. 观察设置页面与看板侧边栏样式变化

预期:
1. 进入 Preferences 设置页
2. Users Settings Style 下拉框展示可选样式
3. 选择后保存成功
4. 设置页面与看板侧边栏呈现所选样式

### 直接 URL 访问后修改 [替代]
步骤:
1. 用户直接访问 /settings/preferences
2. 修改 Users Settings Style 并保存

预期:
1. 直接进入 Preferences 页
2. 样式修改生效

### 选择首末项并持久化 [边界]
步骤:
1. 用户在 Users Settings Style 中选择首项保存
2. 刷新页面验证
3. 再选择末项保存
4. 刷新页面验证

预期:
1. 首项与末项均正常保存
2. 刷新后选中项保持不变
3. 页面样式与所选一致

### 未登录访问 [负向]
步骤:
1. 未登录用户直接访问 /settings/preferences

预期:
1. 页面被重定向至登录页

### 切换用户设置样式为 Default [正向]
步骤:
1. 在 Users Settings Style 下拉选择 Default

预期:
1. 下拉框显示 Default
2. Current Value 列更新为 Default
3. 设置即时保存（WebSocket patch 请求发送）
4. 用户设置页面使用默认样式展示

### 切换用户设置样式为 Compact [正向]
步骤:
1. 在 Users Settings Style 下拉选择 Compact

预期:
1. 下拉框显示 Compact
2. Current Value 列更新为 Compact
3. 设置即时保存
4. 用户设置页面使用紧凑样式展示

### 快速连续切换样式 [边界]
步骤:
1. 在 Users Settings Style 下拉中快速切换 Default -> Compact -> Default

预期:
1. 最终显示最后一次选择的值
2. 最后一次选择通过 WebSocket 发送 patch 请求
3. 无冲突提示

### 未登录访问 [负向] （来自 case_prospector）
步骤:
1. 未登录状态下直接访问 /settings/preferences

预期:
1. 页面重定向至登录页面
2. 无法查看或修改用户设置样式

## 来源依据
- `docs/For_Users/settings.md#Preferences`: "The option 'Compact sidebar' let's you choose the style of your sidebar (applicable for both settings and board sidebars)."
- `依据通用经验`: 样式偏好应即时生效并持久化
- `依据实测观察`: Users Settings Style 下拉包含 Default / Compact 两个选项，切换即时生效

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 用户设置样式_正向 | settings | - 用户已登录系统并访问 /settings/preferences 页面 用户已登录系统，位于 Preferences 设置页面。 | 1. 用户点击顶部用户头像下拉菜单中的 Settings<br>2. 在左侧边栏点击 Preferences 进入 Preferences 页面<br>3. 在 Users Settings Style 下拉框中选择一个样式<br>4. 保存或等待自动保存<br>5. 观察设置页面与看板侧边栏样式变化<br>1. 用户直接访问 /settings/preferences<br>2. 修改 Users Settings Style 并保存<br>1. 在 Users Settings Style 下拉选择 Default<br>1. 在 Users Settings Style 下拉选择 Compact | 1. 进入 Preferences 设置页<br>2. Users Settings Style 下拉框展示可选样式<br>3. 选择后保存成功<br>4. 设置页面与看板侧边栏呈现所选样式<br>1. 直接进入 Preferences 页<br>2. 样式修改生效<br>1. 下拉框显示 Default<br>2. Current Value 列更新为 Default<br>3. 设置即时保存（WebSocket patch 请求发送）<br>4. 用户设置页面使用默认样式展示<br>1. 下拉框显示 Compact<br>2. Current Value 列更新为 Compact<br>3. 设置即时保存<br>4. 用户设置页面使用紧凑样式展示 | `docs/For_Users/settings.md#Preferences`: "The option 'Compact sidebar' let's you choose the style of your sidebar (applicable for both settings and board sidebars)."<br>`依据通用经验`: 样式偏好应即时生效并持久化 |
| 用户设置样式_反向 | settings | - 用户已登录系统并访问 /settings/preferences 页面 用户已登录系统，位于 Preferences 设置页面。 | 1. 用户在 Users Settings Style 中选择首项保存<br>2. 刷新页面验证<br>3. 再选择末项保存<br>4. 刷新页面验证<br>1. 未登录用户直接访问 /settings/preferences<br>1. 在 Users Settings Style 下拉中快速切换 Default -＞ Compact -＞ Default<br>1. 未登录状态下直接访问 /settings/preferences | 1. 首项与末项均正常保存<br>2. 刷新后选中项保持不变<br>3. 页面样式与所选一致<br>1. 页面被重定向至登录页<br>1. 最终显示最后一次选择的值<br>2. 最后一次选择通过 WebSocket 发送 patch 请求<br>3. 无冲突提示<br>1. 页面重定向至登录页面<br>2. 无法查看或修改用户设置样式 | `docs/For_Users/settings.md#Preferences`: "The option 'Compact sidebar' let's you choose the style of your sidebar (applicable for both settings and board sidebars)."<br>`依据通用经验`: 样式偏好应即时生效并持久化 |
