# 邮件通知投递模式
by: case_designer, case_prospector
功能点编码: fc-settings-preferences-email-delivery-mode

## 关联功能
- 编码: fc-settings-preferences-email-delivery-mode
- 模块: settings
- 依赖前置功能点: fc-account-local-login, fc-notification-unread-popup

## 前置条件
用户已登录系统并已进入 Settings > Preferences 页面，且邮件通知功能已启用。
用户已登录系统，位于 Preferences 设置页面。

## 用例列表

### 主流程 - 切换投递模式 [正向]
步骤:
1. 用户点击顶部用户头像下拉菜单中的 Settings
2. 在左侧边栏点击 Preferences 进入 Preferences 页面
3. 在 Email Notifications Delivery Mode 下拉框中选择一个模式
4. 保存或等待自动保存

预期:
1. 进入 Preferences 设置页
2. Email Notifications Delivery Mode 下拉框展示可选模式
3. 选择新模式后保存成功
4. 邮件通知按所选模式投递

### 直接 URL 访问后修改 [替代]
步骤:
1. 用户直接访问 /settings/preferences
2. 修改 Email Notifications Delivery Mode 并保存

预期:
1. 直接进入 Preferences 页
2. 投递模式修改生效

### 切换模式后验证持久化 [边界]
步骤:
1. 用户在 Email Notifications Delivery Mode 中切换不同模式多次
2. 最终选择一个模式
3. 刷新页面

预期:
1. 每次切换均保存
2. 页面刷新后选中项为最终选择的模式

### 未登录访问 [负向]
步骤:
1. 未登录用户直接访问 /settings/preferences

预期:
1. 页面被重定向至登录页

### 切换邮件通知投递模式 [正向]
步骤:
1. 进入 Settings > Preferences 页面
2. 定位到 Email Notifications Delivery Mode 行
3. 点击当前值为 "Instant then Batched" 的下拉框
4. 在弹出的选项中选择其他可用模式

预期:
1. Preferences 页面正确加载，Email Notifications Delivery Mode 显示当前值
2. 下拉框弹出并展示可选投递模式
3. 选择新模式后，Current Value 列即时更新
4. 邮件通知按所选模式投递

### 邮件通知关闭时修改投递模式 [边界]
步骤:
1. 将 Email Notifications Enabled 设为 Disabled
2. 尝试修改 Email Notifications Delivery Mode

预期:
1. 投递模式字段仍可被修改，但修改后不影响通知行为（因为邮件通知整体已关闭）

### 未登录直接修改邮件投递模式 [负向]
步骤:
1. 未登录状态下直接访问 /settings/preferences

预期:
1. 页面重定向至登录页，未授权用户无法修改邮件投递模式

## 来源依据
- `docs/For_Users/settings.md#Preferences`: "In the preferences section you can choose the language in which you will see 4ga Boards."
- `依据通用经验`: 投递模式切换应即时或保存后生效，刷新保持
- `依据实测观察`: Preferences 页面 Email Notifications Delivery Mode 为下拉选择控件，当前值为 "Instant then Batched"，修改后即时生效

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 邮件通知投递模式_正向 | settings | 用户已登录系统并已进入 Settings ＞ Preferences 页面，且邮件通知功能已启用。 用户已登录系统，位于 Preferences 设置页面。 | 1. 用户点击顶部用户头像下拉菜单中的 Settings<br>2. 在左侧边栏点击 Preferences 进入 Preferences 页面<br>3. 在 Email Notifications Delivery Mode 下拉框中选择一个模式<br>4. 保存或等待自动保存<br>1. 用户直接访问 /settings/preferences<br>2. 修改 Email Notifications Delivery Mode 并保存<br>1. 进入 Settings ＞ Preferences 页面<br>2. 定位到 Email Notifications Delivery Mode 行<br>3. 点击当前值为 "Instant then Batched" 的下拉框<br>4. 在弹出的选项中选择其他可用模式 | 1. 进入 Preferences 设置页<br>2. Email Notifications Delivery Mode 下拉框展示可选模式<br>3. 选择新模式后保存成功<br>4. 邮件通知按所选模式投递<br>1. 直接进入 Preferences 页<br>2. 投递模式修改生效<br>1. Preferences 页面正确加载，Email Notifications Delivery Mode 显示当前值<br>2. 下拉框弹出并展示可选投递模式<br>3. 选择新模式后，Current Value 列即时更新<br>4. 邮件通知按所选模式投递 | `docs/For_Users/settings.md#Preferences`: "In the preferences section you can choose the language in which you will see 4ga Boards."<br>`依据通用经验`: 投递模式切换应即时或保存后生效，刷新保持 |
| 邮件通知投递模式_反向 | settings | 用户已登录系统并已进入 Settings ＞ Preferences 页面，且邮件通知功能已启用。 用户已登录系统，位于 Preferences 设置页面。 | 1. 用户在 Email Notifications Delivery Mode 中切换不同模式多次<br>2. 最终选择一个模式<br>3. 刷新页面<br>1. 未登录用户直接访问 /settings/preferences<br>1. 将 Email Notifications Enabled 设为 Disabled<br>2. 尝试修改 Email Notifications Delivery Mode<br>1. 未登录状态下直接访问 /settings/preferences | 1. 每次切换均保存<br>2. 页面刷新后选中项为最终选择的模式<br>1. 页面被重定向至登录页<br>1. 投递模式字段仍可被修改，但修改后不影响通知行为（因为邮件通知整体已关闭）<br>1. 页面重定向至登录页，未授权用户无法修改邮件投递模式 | `docs/For_Users/settings.md#Preferences`: "In the preferences section you can choose the language in which you will see 4ga Boards."<br>`依据通用经验`: 投递模式切换应即时或保存后生效，刷新保持 |
