# 显示完整到期日
by: case_designer, case_prospector
功能点编码: fc-settings-preferences-show-full-due-dates

## 关联功能
- 编码: fc-settings-preferences-show-full-due-dates
- 模块: settings
- 依赖前置功能点: fc-account-local-login

## 前置条件
- 用户已登录系统并访问 /settings/preferences 页面
用户已登录系统，位于 Preferences 设置页面，看板中存在带到期日的卡片。

## 用例列表

### 主流程 - 启用显示完整到期日 [正向] [过]
步骤:
1. 用户点击顶部用户头像下拉菜单中的 Settings
2. 在左侧边栏点击 Preferences 进入 Preferences 页面
3. 切换 Show Full Due Dates 开关为启用状态
4. 保存或等待自动保存
5. 返回看板查看到期日展示格式

预期:
1. 进入 Preferences 设置页
2. Show Full Due Dates 开关可正常切换
3. 启用后保存成功
4. 看板中到期日以完整格式展示（如 YYYY-MM-DD）

### 禁用显示完整到期日 [正向] [过]

步骤:
1. 用户在 Preferences 页面将 Show Full Due Dates 开关切换为禁用状态
2. 保存后返回看板查看

预期:
1. 禁用后保存成功
2. 看板中到期日以简化格式展示（如相对时间）

### 直接 URL 访问后修改 [替代]
步骤:
1. 用户直接访问 /settings/preferences
2. 切换 Show Full Due Dates 开关

预期:
1. 直接进入 Preferences 页
2. 开关状态修改生效

### 无到期日卡片时切换 [边界]
步骤:
1. 用户在当前所有卡片均无到期日的情况下切换 Show Full Due Dates
2. 保存后返回看板

预期:
1. 设置保存成功
2. 看板正常显示，无异常

### 未登录访问 [负向]
步骤:
1. 未登录用户直接访问 /settings/preferences

预期:
1. 页面被重定向至登录页

### 启用显示完整到期日 [正向] [过]
步骤:
1. 点击 Show Full Due Dates 开关，将其从 Disabled 切换为 Enabled

预期:
1. 开关状态变为 Enabled
2. Current Value 列更新为 Enabled
3. 设置即时保存（WebSocket patch 请求发送）
4. 卡片到期日显示日期和时间

### 禁用显示完整到期日 [正向] （来自 case_prospector） [不过]
步骤:
1. 点击 Show Full Due Dates 开关，将其从 Enabled 切换为 Disabled

预期:
1. 开关状态变为 Disabled
2. Current Value 列更新为 Disabled
3. 设置即时保存
4. 卡片到期日仅显示简要信息，完整日期在 tooltip 中显示

### 快速连续切换开关 [边界]
步骤:
1. 快速连续点击 Show Full Due Dates 开关三次

预期:
1. 最终状态与最后一次点击一致
2. 最后一次状态变更通过 WebSocket 发送 patch 请求
3. 无冲突提示

### 未登录访问 [负向] （来自 case_prospector）
步骤:
1. 未登录状态下直接访问 /settings/preferences

预期:
1. 页面重定向至登录页面
2. 无法查看或修改显示完整到期日设置

## 来源依据
- `docs/For_Users/settings.md#Preferences`: "In the preferences section you can choose the language in which you will see 4ga Boards."
- `依据通用经验`: 日期格式偏好应即时生效，无到期日时系统不应异常
- `依据实测观察`: Show Full Due Dates 开关切换即时生效，描述为"Show due dates with date and time. When disabled, full due dates are shown only in tooltips."

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 显示完整到期日_正向 | settings | - 用户已登录系统并访问 /settings/preferences 页面 用户已登录系统，位于 Preferences 设置页面，看板中存在带到期日的卡片。 | 1. 用户点击顶部用户头像下拉菜单中的 Settings<br>2. 在左侧边栏点击 Preferences 进入 Preferences 页面<br>3. 切换 Show Full Due Dates 开关为启用状态<br>4. 保存或等待自动保存<br>5. 返回看板查看到期日展示格式<br>1. 用户在 Preferences 页面将 Show Full Due Dates 开关切换为禁用状态<br>2. 保存后返回看板查看<br>1. 用户直接访问 /settings/preferences<br>2. 切换 Show Full Due Dates 开关<br>1. 点击 Show Full Due Dates 开关，将其从 Disabled 切换为 Enabled<br>1. 点击 Show Full Due Dates 开关，将其从 Enabled 切换为 Disabled | 1. 进入 Preferences 设置页<br>2. Show Full Due Dates 开关可正常切换<br>3. 启用后保存成功<br>4. 看板中到期日以完整格式展示（如 YYYY-MM-DD）<br>1. 禁用后保存成功<br>2. 看板中到期日以简化格式展示（如相对时间）<br>1. 直接进入 Preferences 页<br>2. 开关状态修改生效<br>1. 开关状态变为 Enabled<br>2. Current Value 列更新为 Enabled<br>3. 设置即时保存（WebSocket patch 请求发送）<br>4. 卡片到期日显示日期和时间<br>1. 开关状态变为 Disabled<br>2. Current Value 列更新为 Disabled<br>3. 设置即时保存<br>4. 卡片到期日仅显示简要信息，完整日期在 tooltip 中显示 | `docs/For_Users/settings.md#Preferences`: "In the preferences section you can choose the language in which you will see 4ga Boards."<br>`依据通用经验`: 日期格式偏好应即时生效，无到期日时系统不应异常 |
| 显示完整到期日_反向 | settings | - 用户已登录系统并访问 /settings/preferences 页面 用户已登录系统，位于 Preferences 设置页面，看板中存在带到期日的卡片。 | 1. 用户在当前所有卡片均无到期日的情况下切换 Show Full Due Dates<br>2. 保存后返回看板<br>1. 未登录用户直接访问 /settings/preferences<br>1. 快速连续点击 Show Full Due Dates 开关三次<br>1. 未登录状态下直接访问 /settings/preferences | 1. 设置保存成功<br>2. 看板正常显示，无异常<br>1. 页面被重定向至登录页<br>1. 最终状态与最后一次点击一致<br>2. 最后一次状态变更通过 WebSocket 发送 patch 请求<br>3. 无冲突提示<br>1. 页面重定向至登录页面<br>2. 无法查看或修改显示完整到期日设置 | `docs/For_Users/settings.md#Preferences`: "In the preferences section you can choose the language in which you will see 4ga Boards."<br>`依据通用经验`: 日期格式偏好应即时生效，无到期日时系统不应异常 |
