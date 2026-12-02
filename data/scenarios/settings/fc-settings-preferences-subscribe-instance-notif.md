# 订阅实例通知（admin）
by: case_designer, case_prospector
功能点编码: fc-settings-preferences-subscribe-instance-notif

## 关联功能
- 编码: fc-settings-preferences-subscribe-instance-notif
- 模块: settings
- 依赖前置功能点: fc-account-local-login, fc-notification-unread-popup

## 前置条件
- 用户已登录系统并访问 /settings/preferences 页面
用户已登录系统，位于 Preferences 设置页面，当前用户具备管理员权限。

## 用例列表

### 主流程 - 启用实例通知订阅 [正向]
步骤:
1. 用户点击顶部用户头像下拉菜单中的 Settings
2. 在左侧边栏点击 Preferences 进入 Preferences 页面
3. 切换 Subscribe to instance notifications (admin) 开关为启用状态
4. 保存或等待自动保存
5. 触发一条实例级通知并验证是否收到

预期:
1. 进入 Preferences 设置页
2. Subscribe to instance notifications (admin) 开关可正常切换
3. 启用后保存成功
4. 实例级通知（如系统公告）正常投递至该用户

### 禁用实例通知订阅 [正向]
步骤:
1. 管理员用户在 Preferences 页面将该开关切换为禁用状态
2. 保存后触发实例级通知验证

预期:
1. 禁用后保存成功
2. 实例级通知不再投递至该用户

### 直接 URL 访问后修改 [替代]
步骤:
1. 管理员用户直接访问 /settings/preferences
2. 切换 Subscribe to instance notifications (admin) 开关

预期:
1. 直接进入 Preferences 页
2. 开关状态修改生效

### 非管理员用户查看开关状态 [边界]
步骤:
1. 非管理员用户登录并进入 Preferences 页面
2. 查看 Subscribe to instance notifications (admin) 区域

预期:
1. 该开关不可见或处于禁用状态且无法启用
2. 或系统提示需要管理员权限

### 未登录访问 [负向]
步骤:
1. 未登录用户直接访问 /settings/preferences

预期:
1. 页面被重定向至登录页

### 启用订阅实例通知 [正向]
步骤:
1. 点击 Subscribe to instance notifications 开关，将其切换为 Enabled

预期:
1. 开关状态变为 Enabled
2. Current Value 列更新为 Enabled
3. 设置即时保存（WebSocket patch 请求发送）
4. 用户自动订阅实例级通知

### 禁用订阅实例通知 [正向]
步骤:
1. 点击 Subscribe to instance notifications 开关，将其切换为 Disabled

预期:
1. 开关状态变为 Disabled
2. Current Value 列更新为 Disabled
3. 设置即时保存
4. 用户不再自动订阅实例级通知

### 非 admin 用户查看 [边界]
步骤:
1. 使用非 admin 用户登录并访问 /settings/preferences
2. 查看 Subscribe to instance notifications 开关

预期:
1. 开关显示在页面上
2. 标注"(admin only)"
3. 非 admin 用户可切换开关，但实际权限由后端控制

### 未登录访问 [负向] （来自 case_prospector）
步骤:
1. 未登录状态下直接访问 /settings/preferences

预期:
1. 页面重定向至登录页面
2. 无法查看或修改订阅实例通知设置

## 来源依据
- `docs/For_Users/settings.md#Preferences`: "In the preferences section you can choose the language in which you will see 4ga Boards."
- `依据通用经验`: admin 专属开关应对非管理员隐藏或置灰，防止权限误操作
- `依据实测观察`: Subscribe to instance notifications 开关切换即时生效，标注(admin only)

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 订阅实例通知（admin）_正向 | settings | - 用户已登录系统并访问 /settings/preferences 页面 用户已登录系统，位于 Preferences 设置页面，当前用户具备管理员权限。 | 1. 用户点击顶部用户头像下拉菜单中的 Settings<br>2. 在左侧边栏点击 Preferences 进入 Preferences 页面<br>3. 切换 Subscribe to instance notifications (admin) 开关为启用状态<br>4. 保存或等待自动保存<br>5. 触发一条实例级通知并验证是否收到<br>1. 管理员用户在 Preferences 页面将该开关切换为禁用状态<br>2. 保存后触发实例级通知验证<br>1. 管理员用户直接访问 /settings/preferences<br>2. 切换 Subscribe to instance notifications (admin) 开关<br>1. 点击 Subscribe to instance notifications 开关，将其切换为 Enabled<br>1. 点击 Subscribe to instance notifications 开关，将其切换为 Disabled | 1. 进入 Preferences 设置页<br>2. Subscribe to instance notifications (admin) 开关可正常切换<br>3. 启用后保存成功<br>4. 实例级通知（如系统公告）正常投递至该用户<br>1. 禁用后保存成功<br>2. 实例级通知不再投递至该用户<br>1. 直接进入 Preferences 页<br>2. 开关状态修改生效<br>1. 开关状态变为 Enabled<br>2. Current Value 列更新为 Enabled<br>3. 设置即时保存（WebSocket patch 请求发送）<br>4. 用户自动订阅实例级通知<br>1. 开关状态变为 Disabled<br>2. Current Value 列更新为 Disabled<br>3. 设置即时保存<br>4. 用户不再自动订阅实例级通知 | `docs/For_Users/settings.md#Preferences`: "In the preferences section you can choose the language in which you will see 4ga Boards."<br>`依据通用经验`: admin 专属开关应对非管理员隐藏或置灰，防止权限误操作 |
| 订阅实例通知（admin）_反向 | settings | - 用户已登录系统并访问 /settings/preferences 页面 用户已登录系统，位于 Preferences 设置页面，当前用户具备管理员权限。 | 1. 非管理员用户登录并进入 Preferences 页面<br>2. 查看 Subscribe to instance notifications (admin) 区域<br>1. 未登录用户直接访问 /settings/preferences<br>1. 使用非 admin 用户登录并访问 /settings/preferences<br>2. 查看 Subscribe to instance notifications 开关<br>1. 未登录状态下直接访问 /settings/preferences | 1. 该开关不可见或处于禁用状态且无法启用<br>2. 或系统提示需要管理员权限<br>1. 页面被重定向至登录页<br>1. 开关显示在页面上<br>2. 标注"(admin only)"<br>3. 非 admin 用户可切换开关，但实际权限由后端控制<br>1. 页面重定向至登录页面<br>2. 无法查看或修改订阅实例通知设置 | `docs/For_Users/settings.md#Preferences`: "In the preferences section you can choose the language in which you will see 4ga Boards."<br>`依据通用经验`: admin 专属开关应对非管理员隐藏或置灰，防止权限误操作 |
