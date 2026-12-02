# 启用/禁用邮件通知
by: case_designer, case_prospector
功能点编码: fc-settings-preferences-email-enabled

## 关联功能
- 编码: fc-settings-preferences-email-enabled
- 模块: settings
- 依赖前置功能点: fc-account-local-login, fc-notification-unread-popup

## 前置条件
用户已登录系统并已进入 Settings > Preferences 页面。
用户已登录系统，位于 Preferences 设置页面。

## 用例列表

### 主流程 - 启用邮件通知 [正向]
步骤:
1. 用户点击顶部用户头像下拉菜单中的 Settings
2. 在左侧边栏点击 Preferences 进入 Preferences 页面
3. 切换 Email Notifications Enabled 开关为启用状态
4. 保存或等待自动保存
5. 触发一封通知邮件验证是否收到

预期:
1. 进入 Preferences 设置页
2. Email Notifications Enabled 开关可正常切换
3. 启用后保存成功
4. 后续系统通知正常发送邮件

### 禁用邮件通知 [正向]
步骤:
1. 用户在 Preferences 页面将 Email Notifications Enabled 开关切换为禁用状态
2. 保存并触发通知

预期:
1. 禁用保存成功
2. 后续系统通知不再发送邮件

### 直接 URL 访问后修改 [替代]
步骤:
1. 用户直接访问 /settings/preferences
2. 切换 Email Notifications Enabled 开关状态

预期:
1. 直接进入 Preferences 页
2. 开关状态修改生效

### 连续快速切换开关 [边界]
步骤:
1. 用户在 Email Notifications Enabled 开关上连续快速切换启用/禁用多次
2. 等待并验证最终状态

预期:
1. 每次切换状态均正确保存
2. 最终状态与最后一次操作一致
3. 不会因快速切换导致状态错乱或报错

### 未登录访问 [负向]
步骤:
1. 未登录用户直接访问 /settings/preferences

预期:
1. 页面被重定向至登录页

### 启用邮件通知 [正向]
步骤:
1. 进入 Settings > Preferences 页面
2. 定位到 Email Notifications Enabled 行
3. 点击 Toggle 按钮将状态从 Disabled 切换为 Enabled

预期:
1. Toggle 状态从 Disabled 变为 Enabled
2. Current Value 列同步更新为 Enabled
3. 用户开始接收邮件通知

### 禁用邮件通知 [正向] （来自 case_prospector）
步骤:
1. 进入 Settings > Preferences 页面
2. 定位到 Email Notifications Enabled 行
3. 点击 Toggle 按钮将状态从 Enabled 切换为 Disabled

预期:
1. Toggle 状态从 Enabled 变为 Disabled
2. Current Value 列同步更新为 Disabled
3. 用户不再接收邮件通知

### 未验证邮箱启用邮件通知 [边界]
步骤:
1. 使用未验证邮箱的账号登录
2. 进入 Preferences 页面，尝试启用邮件通知

预期:
1. 页面 Email Notifications 区域显示 "(requires email verification)" 提示
2. 系统可能阻止未验证邮箱启用邮件通知，或给出相应提示

### 未登录操作邮件通知开关 [负向]
步骤:
1. 未登录状态下直接访问 /settings/preferences

预期:
1. 页面重定向至登录页，未授权用户无法修改邮件通知设置

## 来源依据
- `docs/For_Users/settings.md#Preferences`: "In the preferences section you can choose the language in which you will see 4ga Boards."
- `依据通用经验`: 开关类设置需防抖处理，最终状态应与用户最后一次操作一致
- `依据实测观察`: Preferences 页面 Email Notifications Enabled 为 Toggle 开关，当前值为 Enabled，切换后即时生效；该区域标题旁标注 "(requires email verification)"

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 启用/禁用邮件通知_正向 | settings | 用户已登录系统并已进入 Settings ＞ Preferences 页面。 用户已登录系统，位于 Preferences 设置页面。 | 1. 用户点击顶部用户头像下拉菜单中的 Settings<br>2. 在左侧边栏点击 Preferences 进入 Preferences 页面<br>3. 切换 Email Notifications Enabled 开关为启用状态<br>4. 保存或等待自动保存<br>5. 触发一封通知邮件验证是否收到<br>1. 用户在 Preferences 页面将 Email Notifications Enabled 开关切换为禁用状态<br>2. 保存并触发通知<br>1. 用户直接访问 /settings/preferences<br>2. 切换 Email Notifications Enabled 开关状态<br>1. 进入 Settings ＞ Preferences 页面<br>2. 定位到 Email Notifications Enabled 行<br>3. 点击 Toggle 按钮将状态从 Disabled 切换为 Enabled<br>1. 进入 Settings ＞ Preferences 页面<br>2. 定位到 Email Notifications Enabled 行<br>3. 点击 Toggle 按钮将状态从 Enabled 切换为 Disabled | 1. 进入 Preferences 设置页<br>2. Email Notifications Enabled 开关可正常切换<br>3. 启用后保存成功<br>4. 后续系统通知正常发送邮件<br>1. 禁用保存成功<br>2. 后续系统通知不再发送邮件<br>1. 直接进入 Preferences 页<br>2. 开关状态修改生效<br>1. Toggle 状态从 Disabled 变为 Enabled<br>2. Current Value 列同步更新为 Enabled<br>3. 用户开始接收邮件通知<br>1. Toggle 状态从 Enabled 变为 Disabled<br>2. Current Value 列同步更新为 Disabled<br>3. 用户不再接收邮件通知 | `docs/For_Users/settings.md#Preferences`: "In the preferences section you can choose the language in which you will see 4ga Boards."<br>`依据通用经验`: 开关类设置需防抖处理，最终状态应与用户最后一次操作一致 |
| 启用/禁用邮件通知_反向 | settings | 用户已登录系统并已进入 Settings ＞ Preferences 页面。 用户已登录系统，位于 Preferences 设置页面。 | 1. 用户在 Email Notifications Enabled 开关上连续快速切换启用/禁用多次<br>2. 等待并验证最终状态<br>1. 未登录用户直接访问 /settings/preferences<br>1. 使用未验证邮箱的账号登录<br>2. 进入 Preferences 页面，尝试启用邮件通知<br>1. 未登录状态下直接访问 /settings/preferences | 1. 每次切换状态均正确保存<br>2. 最终状态与最后一次操作一致<br>3. 不会因快速切换导致状态错乱或报错<br>1. 页面被重定向至登录页<br>1. 页面 Email Notifications 区域显示 "(requires email verification)" 提示<br>2. 系统可能阻止未验证邮箱启用邮件通知，或给出相应提示<br>1. 页面重定向至登录页，未授权用户无法修改邮件通知设置 | `docs/For_Users/settings.md#Preferences`: "In the preferences section you can choose the language in which you will see 4ga Boards."<br>`依据通用经验`: 开关类设置需防抖处理，最终状态应与用户最后一次操作一致 |
