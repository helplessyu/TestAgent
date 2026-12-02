# 自动订阅新加入的看板
by: case_designer, case_prospector
功能点编码: fc-settings-preferences-subscribe-new-boards

## 关联功能
- 编码: fc-settings-preferences-subscribe-new-boards
- 模块: settings
- 依赖前置功能点: fc-account-local-login

## 前置条件
- 用户已登录系统并访问 /settings/preferences 页面
用户已登录系统，位于 Preferences 设置页面。

## 用例列表

### 主流程 - 启用自动订阅新看板 [正向]
步骤:
1. 用户点击顶部用户头像下拉菜单中的 Settings
2. 在左侧边栏点击 Preferences 进入 Preferences 页面
3. 切换 Subscribe to new boards 开关为启用状态
4. 保存或等待自动保存
5. 被邀请加入或新建一个看板后验证是否自动订阅

预期:
1. 进入 Preferences 设置页
2. Subscribe to new boards 开关可正常切换
3. 启用后保存成功
4. 用户自动成为新加入看板的订阅者并接收相关通知

### 禁用自动订阅 [正向]
步骤:
1. 用户在 Preferences 页面将 Subscribe to new boards 开关切换为禁用状态
2. 保存后加入新看板验证

预期:
1. 禁用后保存成功
2. 用户加入新看板时不会自动订阅，需手动订阅才能接收通知

### 直接 URL 访问后修改 [替代]
步骤:
1. 用户直接访问 /settings/preferences
2. 切换 Subscribe to new boards 开关

预期:
1. 直接进入 Preferences 页
2. 开关状态修改生效

### 开关状态持久化 [边界]
步骤:
1. 用户启用 Subscribe to new boards 后刷新 Preferences 页面
2. 再禁用后刷新 Preferences 页面

预期:
1. 刷新后开关状态与上次保存一致
2. 禁用后刷新同样保持一致

### 未登录访问 [负向]
步骤:
1. 未登录用户直接访问 /settings/preferences

预期:
1. 页面被重定向至登录页

### 启用自动订阅新看板 [正向]
步骤:
1. 点击 Subscribe to new boards 开关，将其切换为 Enabled

预期:
1. 开关状态变为 Enabled
2. Current Value 列更新为 Enabled
3. 设置即时保存（WebSocket patch 请求发送）
4. 用户加入新看板时自动订阅

### 禁用自动订阅新看板 [正向]
步骤:
1. 点击 Subscribe to new boards 开关，将其切换为 Disabled

预期:
1. 开关状态变为 Disabled
2. Current Value 列更新为 Disabled
3. 设置即时保存
4. 用户加入新看板时不会自动订阅

### 快速连续切换开关 [边界]
步骤:
1. 快速连续点击 Subscribe to new boards 开关三次

预期:
1. 最终状态与最后一次点击一致
2. 最后一次状态变更通过 WebSocket 发送 patch 请求
3. 无冲突提示

### 未登录访问 [负向] （来自 case_prospector）
步骤:
1. 未登录状态下直接访问 /settings/preferences

预期:
1. 页面重定向至登录页面
2. 无法查看或修改自动订阅新看板设置

## 来源依据
- `docs/For_Users/settings.md#Preferences`: "In the preferences section you can choose the language in which you will see 4ga Boards. You can also set if you want to be automatically subscribed to the cards created by you."
- `依据通用经验`: 自动订阅偏好应与账号绑定，刷新或重新登录后保持
- `依据实测观察`: Subscribe to new boards 开关切换即时生效，描述为"Automatically subscribe to boards I join."

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 自动订阅新加入的看板_正向 | settings | - 用户已登录系统并访问 /settings/preferences 页面 用户已登录系统，位于 Preferences 设置页面。 | 1. 用户点击顶部用户头像下拉菜单中的 Settings<br>2. 在左侧边栏点击 Preferences 进入 Preferences 页面<br>3. 切换 Subscribe to new boards 开关为启用状态<br>4. 保存或等待自动保存<br>5. 被邀请加入或新建一个看板后验证是否自动订阅<br>1. 用户在 Preferences 页面将 Subscribe to new boards 开关切换为禁用状态<br>2. 保存后加入新看板验证<br>1. 用户直接访问 /settings/preferences<br>2. 切换 Subscribe to new boards 开关<br>1. 点击 Subscribe to new boards 开关，将其切换为 Enabled<br>1. 点击 Subscribe to new boards 开关，将其切换为 Disabled | 1. 进入 Preferences 设置页<br>2. Subscribe to new boards 开关可正常切换<br>3. 启用后保存成功<br>4. 用户自动成为新加入看板的订阅者并接收相关通知<br>1. 禁用后保存成功<br>2. 用户加入新看板时不会自动订阅，需手动订阅才能接收通知<br>1. 直接进入 Preferences 页<br>2. 开关状态修改生效<br>1. 开关状态变为 Enabled<br>2. Current Value 列更新为 Enabled<br>3. 设置即时保存（WebSocket patch 请求发送）<br>4. 用户加入新看板时自动订阅<br>1. 开关状态变为 Disabled<br>2. Current Value 列更新为 Disabled<br>3. 设置即时保存<br>4. 用户加入新看板时不会自动订阅 | `docs/For_Users/settings.md#Preferences`: "In the preferences section you can choose the language in which you will see 4ga Boards. You can also set if you want to be automatically subscribed to the cards created by you."<br>`依据通用经验`: 自动订阅偏好应与账号绑定，刷新或重新登录后保持 |
| 自动订阅新加入的看板_反向 | settings | - 用户已登录系统并访问 /settings/preferences 页面 用户已登录系统，位于 Preferences 设置页面。 | 1. 用户启用 Subscribe to new boards 后刷新 Preferences 页面<br>2. 再禁用后刷新 Preferences 页面<br>1. 未登录用户直接访问 /settings/preferences<br>1. 快速连续点击 Subscribe to new boards 开关三次<br>1. 未登录状态下直接访问 /settings/preferences | 1. 刷新后开关状态与上次保存一致<br>2. 禁用后刷新同样保持一致<br>1. 页面被重定向至登录页<br>1. 最终状态与最后一次点击一致<br>2. 最后一次状态变更通过 WebSocket 发送 patch 请求<br>3. 无冲突提示<br>1. 页面重定向至登录页面<br>2. 无法查看或修改自动订阅新看板设置 | `docs/For_Users/settings.md#Preferences`: "In the preferences section you can choose the language in which you will see 4ga Boards. You can also set if you want to be automatically subscribed to the cards created by you."<br>`依据通用经验`: 自动订阅偏好应与账号绑定，刷新或重新登录后保持 |
