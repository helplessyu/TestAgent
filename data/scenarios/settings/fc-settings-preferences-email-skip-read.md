# 已读跳过邮件通知
by: case_designer, case_prospector
功能点编码: fc-settings-preferences-email-skip-read

## 关联功能
- 编码: fc-settings-preferences-email-skip-read
- 模块: settings
- 依赖前置功能点: fc-account-local-login, fc-notification-unread-popup

## 前置条件
用户已登录系统并已进入 Settings > Preferences 页面，邮件通知功能已启用。
用户已登录系统，位于 Preferences 设置页面，邮件通知已启用。

## 用例列表

### 主流程 - 启用已读跳过 [正向]
步骤:
1. 用户点击顶部用户头像下拉菜单中的 Settings
2. 在左侧边栏点击 Preferences 进入 Preferences 页面
3. 切换 Skip Emails for Read Notifications 开关为启用状态
4. 保存或等待自动保存
5. 将一条通知标记为已读并验证是否收到邮件

预期:
1. 进入 Preferences 设置页
2. Skip Emails for Read Notifications 开关可正常切换
3. 启用后保存成功
4. 已读通知不再发送对应的邮件

### 禁用已读跳过 [正向]
步骤:
1. 用户在 Preferences 页面将该开关切换为禁用状态
2. 保存后将通知标记为已读并验证

预期:
1. 禁用后保存成功
2. 已读通知仍发送对应的邮件

### 直接 URL 访问后修改 [替代]
步骤:
1. 用户直接访问 /settings/preferences
2. 切换 Skip Emails for Read Notifications 开关

预期:
1. 直接进入 Preferences 页
2. 开关状态修改生效

### 开关依赖于邮件总开关 [边界]
步骤:
1. 用户将 Email Notifications Enabled 禁用
2. 查看 Skip Emails for Read Notifications 开关状态

预期:
1. 若邮件总开关关闭，已读跳过开关自动禁用或提示需先启用邮件通知
2. 或系统仍可保存已读跳过设置，待总开关恢复后生效

### 未登录访问 [负向]
步骤:
1. 未登录用户直接访问 /settings/preferences

预期:
1. 页面被重定向至登录页

### 启用已读跳过邮件通知 [正向]
步骤:
1. 进入 Settings > Preferences 页面
2. 定位到 Skip Emails for Read Notifications 行
3. 点击 Toggle 按钮将状态切换为 Enabled

预期:
1. Toggle 状态变为 Enabled
2. Current Value 列同步更新为 Enabled
3. 当通知已在应用内被阅读时，不再发送对应邮件通知

### 禁用已读跳过邮件通知 [正向]
步骤:
1. 进入 Settings > Preferences 页面
2. 定位到 Skip Emails for Read Notifications 行
3. 点击 Toggle 按钮将状态切换为 Disabled

预期:
1. Toggle 状态变为 Disabled
2. Current Value 列同步更新为 Disabled
3. 即使通知已在应用内被阅读，仍会发送对应邮件通知

### 邮件通知关闭时已读跳过设置仍有效 [边界]
步骤:
1. 将 Email Notifications Enabled 设为 Disabled
2. 修改 Skip Emails for Read Notifications 状态

预期:
1. 设置值可以被修改并保存
2. 由于邮件通知整体已关闭，该设置在当前不产生实际影响

### 未登录修改已读跳过设置 [负向]
步骤:
1. 未登录状态下直接访问 /settings/preferences

预期:
1. 页面重定向至登录页，未授权用户无法修改该设置

## 来源依据
- `docs/For_Users/settings.md#Preferences`: "In the preferences section you can choose the language in which you will see 4ga Boards."
- `依据通用经验`: 子开关通常受父开关控制，父开关关闭时子开关应置灰或给出关联提示
- `依据实测观察`: Preferences 页面 Skip Emails for Read Notifications 为 Toggle 开关，当前值为 Enabled，描述为 "Prevents sending email notifications if the notification was already read in the app before delivery"

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 已读跳过邮件通知_正向 | settings | 用户已登录系统并已进入 Settings ＞ Preferences 页面，邮件通知功能已启用。 用户已登录系统，位于 Preferences 设置页面，邮件通知已启用。 | 1. 用户点击顶部用户头像下拉菜单中的 Settings<br>2. 在左侧边栏点击 Preferences 进入 Preferences 页面<br>3. 切换 Skip Emails for Read Notifications 开关为启用状态<br>4. 保存或等待自动保存<br>5. 将一条通知标记为已读并验证是否收到邮件<br>1. 用户在 Preferences 页面将该开关切换为禁用状态<br>2. 保存后将通知标记为已读并验证<br>1. 用户直接访问 /settings/preferences<br>2. 切换 Skip Emails for Read Notifications 开关<br>1. 进入 Settings ＞ Preferences 页面<br>2. 定位到 Skip Emails for Read Notifications 行<br>3. 点击 Toggle 按钮将状态切换为 Enabled<br>1. 进入 Settings ＞ Preferences 页面<br>2. 定位到 Skip Emails for Read Notifications 行<br>3. 点击 Toggle 按钮将状态切换为 Disabled | 1. 进入 Preferences 设置页<br>2. Skip Emails for Read Notifications 开关可正常切换<br>3. 启用后保存成功<br>4. 已读通知不再发送对应的邮件<br>1. 禁用后保存成功<br>2. 已读通知仍发送对应的邮件<br>1. 直接进入 Preferences 页<br>2. 开关状态修改生效<br>1. Toggle 状态变为 Enabled<br>2. Current Value 列同步更新为 Enabled<br>3. 当通知已在应用内被阅读时，不再发送对应邮件通知<br>1. Toggle 状态变为 Disabled<br>2. Current Value 列同步更新为 Disabled<br>3. 即使通知已在应用内被阅读，仍会发送对应邮件通知 | `docs/For_Users/settings.md#Preferences`: "In the preferences section you can choose the language in which you will see 4ga Boards."<br>`依据通用经验`: 子开关通常受父开关控制，父开关关闭时子开关应置灰或给出关联提示 |
| 已读跳过邮件通知_反向 | settings | 用户已登录系统并已进入 Settings ＞ Preferences 页面，邮件通知功能已启用。 用户已登录系统，位于 Preferences 设置页面，邮件通知已启用。 | 1. 用户将 Email Notifications Enabled 禁用<br>2. 查看 Skip Emails for Read Notifications 开关状态<br>1. 未登录用户直接访问 /settings/preferences<br>1. 将 Email Notifications Enabled 设为 Disabled<br>2. 修改 Skip Emails for Read Notifications 状态<br>1. 未登录状态下直接访问 /settings/preferences | 1. 若邮件总开关关闭，已读跳过开关自动禁用或提示需先启用邮件通知<br>2. 或系统仍可保存已读跳过设置，待总开关恢复后生效<br>1. 页面被重定向至登录页<br>1. 设置值可以被修改并保存<br>2. 由于邮件通知整体已关闭，该设置在当前不产生实际影响<br>1. 页面重定向至登录页，未授权用户无法修改该设置 | `docs/For_Users/settings.md#Preferences`: "In the preferences section you can choose the language in which you will see 4ga Boards."<br>`依据通用经验`: 子开关通常受父开关控制，父开关关闭时子开关应置灰或给出关联提示 |
