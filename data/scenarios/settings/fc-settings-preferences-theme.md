# 修改主题
by: case_designer, case_prospector
功能点编码: fc-settings-preferences-theme

## 关联功能
- 编码: fc-settings-preferences-theme
- 模块: settings
- 依赖前置功能点: fc-account-local-login

## 前置条件
- 用户已登录系统并访问 /settings/preferences 页面
用户已登录系统，位于 Preferences 设置页面。

## 用例列表

### 主流程 - 切换主题 [正向]
步骤:
1. 用户点击顶部用户头像下拉菜单中的 Settings
2. 在左侧边栏点击 Preferences 进入 Preferences 页面
3. 在 Theme 下拉框中选择一个主题（如 Dark）
4. 保存或等待自动保存
5. 观察整个应用界面主题变化

预期:
1. 进入 Preferences 设置页
2. Theme 下拉框展示可选主题
3. 选择后保存成功
4. 整个应用界面主题切换为所选主题

### 直接 URL 访问后修改 [替代]
步骤:
1. 用户直接访问 /settings/preferences
2. 修改 Theme 选项并保存

预期:
1. 直接进入 Preferences 页
2. 主题修改生效，应用界面更新

### 选择首末项并持久化 [边界]
步骤:
1. 用户在 Theme 中选择首项保存
2. 刷新页面验证
3. 再选择末项保存
4. 刷新页面验证

预期:
1. 首项与末项均正常保存
2. 刷新后选中项保持不变
3. 页面主题与所选一致

### 未登录访问 [负向]
步骤:
1. 未登录用户直接访问 /settings/preferences

预期:
1. 页面被重定向至登录页

### 切换主题为 GitHub Dark [正向]
步骤:
1. 在 Theme 下拉选择 GitHub Dark

预期:
1. 下拉框显示 GitHub Dark
2. Current Value 列更新为 GitHub Dark
3. 设置即时保存（WebSocket patch 请求发送）
4. 页面主题切换为深色风格

### 切换主题为 Light [正向]
步骤:
1. 在 Theme 下拉选择 Light

预期:
1. 下拉框显示 Light
2. Current Value 列更新为 Light
3. 设置即时保存
4. 页面主题切换为浅色风格

### 切换主题为 Custom [正向]
步骤:
1. 在 Theme 下拉选择 Custom

预期:
1. 下拉框显示 Custom
2. Current Value 列更新为 Custom
3. 设置即时保存
4. 页面主题切换为自定义风格

### 快速连续切换主题 [边界]
步骤:
1. 在 Theme 下拉中快速切换 Default -> GitHub Dark -> Light -> Default

预期:
1. 最终显示最后一次选择的主题
2. 最后一次选择通过 WebSocket 发送 patch 请求
3. 无冲突提示
4. 页面主题最终与最后一次选择一致

### 未登录访问 [负向] （来自 case_prospector）
步骤:
1. 未登录状态下直接访问 /settings/preferences

预期:
1. 页面重定向至登录页面
2. 无法查看或修改主题设置

## 来源依据
- `docs/For_Users/settings.md#Preferences`: "In the preferences section you can choose the language in which you will see 4ga Boards."
- `依据通用经验`: 主题偏好应全局即时生效并持久化
- `依据实测观察`: Theme 下拉包含 Default / GitHub Dark / Light / Custom 四个选项，均标注 Beta，切换即时生效

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 修改主题_正向 | settings | - 用户已登录系统并访问 /settings/preferences 页面 用户已登录系统，位于 Preferences 设置页面。 | 1. 用户点击顶部用户头像下拉菜单中的 Settings<br>2. 在左侧边栏点击 Preferences 进入 Preferences 页面<br>3. 在 Theme 下拉框中选择一个主题（如 Dark）<br>4. 保存或等待自动保存<br>5. 观察整个应用界面主题变化<br>1. 用户直接访问 /settings/preferences<br>2. 修改 Theme 选项并保存<br>1. 在 Theme 下拉选择 GitHub Dark<br>1. 在 Theme 下拉选择 Light<br>1. 在 Theme 下拉选择 Custom | 1. 进入 Preferences 设置页<br>2. Theme 下拉框展示可选主题<br>3. 选择后保存成功<br>4. 整个应用界面主题切换为所选主题<br>1. 直接进入 Preferences 页<br>2. 主题修改生效，应用界面更新<br>1. 下拉框显示 GitHub Dark<br>2. Current Value 列更新为 GitHub Dark<br>3. 设置即时保存（WebSocket patch 请求发送）<br>4. 页面主题切换为深色风格<br>1. 下拉框显示 Light<br>2. Current Value 列更新为 Light<br>3. 设置即时保存<br>4. 页面主题切换为浅色风格<br>1. 下拉框显示 Custom<br>2. Current Value 列更新为 Custom<br>3. 设置即时保存<br>4. 页面主题切换为自定义风格 | `docs/For_Users/settings.md#Preferences`: "In the preferences section you can choose the language in which you will see 4ga Boards."<br>`依据通用经验`: 主题偏好应全局即时生效并持久化 |
| 修改主题_反向 | settings | - 用户已登录系统并访问 /settings/preferences 页面 用户已登录系统，位于 Preferences 设置页面。 | 1. 用户在 Theme 中选择首项保存<br>2. 刷新页面验证<br>3. 再选择末项保存<br>4. 刷新页面验证<br>1. 未登录用户直接访问 /settings/preferences<br>1. 在 Theme 下拉中快速切换 Default -＞ GitHub Dark -＞ Light -＞ Default<br>1. 未登录状态下直接访问 /settings/preferences | 1. 首项与末项均正常保存<br>2. 刷新后选中项保持不变<br>3. 页面主题与所选一致<br>1. 页面被重定向至登录页<br>1. 最终显示最后一次选择的主题<br>2. 最后一次选择通过 WebSocket 发送 patch 请求<br>3. 无冲突提示<br>4. 页面主题最终与最后一次选择一致<br>1. 页面重定向至登录页面<br>2. 无法查看或修改主题设置 | `docs/For_Users/settings.md#Preferences`: "In the preferences section you can choose the language in which you will see 4ga Boards."<br>`依据通用经验`: 主题偏好应全局即时生效并持久化 |
