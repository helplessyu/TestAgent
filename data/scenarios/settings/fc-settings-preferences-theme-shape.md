# 修改主题形状
by: case_designer, case_prospector
功能点编码: fc-settings-preferences-theme-shape

## 关联功能
- 编码: fc-settings-preferences-theme-shape
- 模块: settings
- 依赖前置功能点: fc-account-local-login

## 前置条件
- 用户已登录系统并访问 /settings/preferences 页面
用户已登录系统，位于 Preferences 设置页面。

## 用例列表

### 主流程 - 切换主题形状 [正向]
步骤:
1. 用户点击顶部用户头像下拉菜单中的 Settings
2. 在左侧边栏点击 Preferences 进入 Preferences 页面
3. 在 Theme Shape 选项中选择 Rounded
4. 保存或等待自动保存
5. 观察界面元素边角样式变化

预期:
1. 进入 Preferences 设置页
2. Theme Shape 展示 Default / Rounded 选项
3. 选择 Rounded 后保存成功
4. 界面按钮、卡片等元素边角变为圆角

### 切换回 Default [正向]
步骤:
1. 用户在 Preferences 页面将 Theme Shape 切换为 Default
2. 保存后观察界面

预期:
1. 切换回 Default 后保存成功
2. 界面元素边角恢复为默认直角或较小圆角

### 直接 URL 访问后修改 [替代]
步骤:
1. 用户直接访问 /settings/preferences
2. 修改 Theme Shape 选项

预期:
1. 直接进入 Preferences 页
2. 主题形状修改生效

### 切换后刷新持久化 [边界]
步骤:
1. 用户选择 Rounded 并保存
2. 刷新 Preferences 页面
3. 再选择 Default 并保存
4. 刷新 Preferences 页面

预期:
1. 每次保存后刷新，选中项保持不变
2. 界面形状与选中项一致

### 未登录访问 [负向]
步骤:
1. 未登录用户直接访问 /settings/preferences

预期:
1. 页面被重定向至登录页

### 切换主题形状为 Default [正向]
步骤:
1. 点击 Theme Shape 按钮组中的 Default 按钮

预期:
1. Default 按钮变为激活状态
2. Current Value 列更新为 Default
3. 设置即时保存（WebSocket patch 请求发送）
4. 页面 UI 元素使用默认直角风格

### 切换主题形状为 Rounded [正向]
步骤:
1. 点击 Theme Shape 按钮组中的 Rounded 按钮

预期:
1. Rounded 按钮变为激活状态
2. Current Value 列更新为 Rounded
3. 设置即时保存
4. 页面 UI 元素使用圆角风格

### 快速连续切换主题形状 [边界]
步骤:
1. 快速连续点击 Theme Shape 按钮组中的 Default -> Rounded -> Default

预期:
1. 最终激活状态与最后一次点击一致
2. 最后一次选择通过 WebSocket 发送 patch 请求
3. 无冲突提示

### 未登录访问 [负向] （来自 case_prospector）
步骤:
1. 未登录状态下直接访问 /settings/preferences

预期:
1. 页面重定向至登录页面
2. 无法查看或修改主题形状设置

## 来源依据
- `docs/For_Users/settings.md#Preferences`: "In the preferences section you can choose the language in which you will see 4ga Boards."
- `依据通用经验`: UI 形状偏好应即时生效并持久化
- `依据实测观察`: Theme Shape 按钮组包含 Default / Rounded 两个选项，切换即时生效

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 修改主题形状_正向 | settings | - 用户已登录系统并访问 /settings/preferences 页面 用户已登录系统，位于 Preferences 设置页面。 | 1. 用户点击顶部用户头像下拉菜单中的 Settings<br>2. 在左侧边栏点击 Preferences 进入 Preferences 页面<br>3. 在 Theme Shape 选项中选择 Rounded<br>4. 保存或等待自动保存<br>5. 观察界面元素边角样式变化<br>1. 用户在 Preferences 页面将 Theme Shape 切换为 Default<br>2. 保存后观察界面<br>1. 用户直接访问 /settings/preferences<br>2. 修改 Theme Shape 选项<br>1. 点击 Theme Shape 按钮组中的 Default 按钮<br>1. 点击 Theme Shape 按钮组中的 Rounded 按钮 | 1. 进入 Preferences 设置页<br>2. Theme Shape 展示 Default / Rounded 选项<br>3. 选择 Rounded 后保存成功<br>4. 界面按钮、卡片等元素边角变为圆角<br>1. 切换回 Default 后保存成功<br>2. 界面元素边角恢复为默认直角或较小圆角<br>1. 直接进入 Preferences 页<br>2. 主题形状修改生效<br>1. Default 按钮变为激活状态<br>2. Current Value 列更新为 Default<br>3. 设置即时保存（WebSocket patch 请求发送）<br>4. 页面 UI 元素使用默认直角风格<br>1. Rounded 按钮变为激活状态<br>2. Current Value 列更新为 Rounded<br>3. 设置即时保存<br>4. 页面 UI 元素使用圆角风格 | `docs/For_Users/settings.md#Preferences`: "In the preferences section you can choose the language in which you will see 4ga Boards."<br>`依据通用经验`: UI 形状偏好应即时生效并持久化 |
| 修改主题形状_反向 | settings | - 用户已登录系统并访问 /settings/preferences 页面 用户已登录系统，位于 Preferences 设置页面。 | 1. 用户选择 Rounded 并保存<br>2. 刷新 Preferences 页面<br>3. 再选择 Default 并保存<br>4. 刷新 Preferences 页面<br>1. 未登录用户直接访问 /settings/preferences<br>1. 快速连续点击 Theme Shape 按钮组中的 Default -＞ Rounded -＞ Default<br>1. 未登录状态下直接访问 /settings/preferences | 1. 每次保存后刷新，选中项保持不变<br>2. 界面形状与选中项一致<br>1. 页面被重定向至登录页<br>1. 最终激活状态与最后一次点击一致<br>2. 最后一次选择通过 WebSocket 发送 patch 请求<br>3. 无冲突提示<br>1. 页面重定向至登录页面<br>2. 无法查看或修改主题形状设置 | `docs/For_Users/settings.md#Preferences`: "In the preferences section you can choose the language in which you will see 4ga Boards."<br>`依据通用经验`: UI 形状偏好应即时生效并持久化 |
