# 查看实例用户列表
by: case_designer, case_prospector
功能点编码: fc-admin-users-list

## 关联功能
- 编码: fc-admin-users-list
- 模块: 实例管理
- 依赖前置功能点: fc-account-local-login, fc-account-sso-github, fc-account-sso-microsoft

## 前置条件
1. 当前用户已以管理员身份登录系统。
2. 已成功导航至 "Settings: Users" 页面（/settings/users）。
管理员已通过本地登录或 SSO 登录，并访问 /settings/users 页面。

## 用例列表

### 正常访问 Users 页面 [正向] ✅ 过
步骤:
1. 管理员登录后点击顶部导航中的 "Settings: Users"。
2. 观察页面加载完成后的用户列表表格。

预期:
1. 页面标题显示为 "Settings: Users"。
2. 表格包含列：User Account Notifications、User Avatar、Name、Username、Admin、Email、Email Verification、Last login、Edit User。
3. 每行展示一个用户的完整信息。
4. 页面顶部显示 "Users (N)" 并展示实际用户数。

### 通过侧边栏导航进入 [替代] ✅ 过
步骤:
1. 从其他页面（如 Dashboard）点击侧边栏的 "Settings"。
2. 在 Settings 页面中选择 "Users" 标签或链接。

预期:
1. 页面正确加载并显示用户列表。
2. 列表内容与直接访问 /settings/users 一致。

### 直接输入 URL 访问 [替代] ✅ 过
步骤:
1. 在浏览器地址栏输入 /settings/users 并回车。

预期:
1. 页面加载成功，列表正常显示，标题与导航入口一致。

### 实例中仅有1个用户 [边界] ⏭️ 受阻
步骤:
1. 访问 Users 页面，确保实例中只有管理员自己一个用户。

预期:
1. 表格仅显示1行数据。
2. 分页控件（First / Previous / Next / Last Page）处于禁用状态。
3. 页面顶部显示 "Users (1)"。

### 非管理员用户访问 [负向] ⏭️ 受阻
步骤:
1. 以普通用户身份登录。
2. 尝试访问 /settings/users。

预期:
1. 页面拒绝访问，返回 403 错误或被重定向到无权访问页面。
2. 不显示用户列表及任何敏感数据。

### 未登录用户访问 [负向] ⏭️ 受阻
步骤:
1. 退出登录状态。
2. 在浏览器地址栏输入 /settings/users 并回车。

预期:
1. 页面重定向到登录页面。
2. 未展示任何用户数据。

### 管理员首次进入 Users 页面 [正向] ✅ 过
步骤:
1. 管理员登录后，点击顶部导航中的 "Settings: Users"（或直接访问 /settings/users）。
2. 观察页面标题、用户数量、表格列和内容。

预期:
1. 页面标题显示为 "Settings: Users"。
2. 页面顶部显示 "Users (N)"，N 为当前实例中的总用户数。
3. 表格包含列：User Account Notifications、User Avatar、Name、Username、Admin、Email、Email Verification、Last login、Edit User。
4. 每行展示一个用户的完整信息，包括头像、名称、邮箱、管理员状态（绿色对勾表示是，灰色表示否）、邮箱验证状态（绿色对勾表示已验证，红色禁止符号表示未验证，灰色表示空）。
5. 表格数据加载完整，无缺失行或列。

### 通过 URL 直接访问 [替代] ✅ 过
步骤:
1. 在浏览器地址栏直接输入 https://demo.4gaboards.com/settings/users 并回车。

预期:
1. 页面正常加载，显示与用户列表相同的内容。
2. 若未登录或会话过期，重定向至登录页面。

### 页面包含大量用户时加载 [边界] ✅ 过
步骤:
1. 进入 Users 页面，观察页面在数据量较大时的加载表现。

预期:
1. 页面加载时间合理（如 3 秒内完成）。
2. 列表分页或滚动加载正常，无卡顿或浏览器无响应。

### 非管理员用户访问 [负向] （来自 case_prospector） ⏭️ 受阻
步骤:
1. 使用非管理员账号登录。
2. 尝试访问 /settings/users 页面。

预期:
1. 页面拒绝访问，显示 403 Forbidden 或重定向至首页/错误页面。
2. 不暴露用户列表数据。

### 未登录用户访问 [负向] （来自 case_prospector） ⏭️ 受阻
步骤:
1. 清除浏览器会话或打开无痕窗口。
2. 直接访问 /settings/users。

预期:
1. 页面重定向至登录页面。
2. 不暴露任何用户列表数据。

## 来源依据
- `依据通用经验`: 管理员查看用户列表场景基于通用后台用户管理设计模式补充。KG 中未提供具体文档来源，docs/For_Users/settings.md 未覆盖实例管理功能。
- `依据通用经验`: 权限控制、未登录拦截属于通用后台安全规则。
- `依据实测观察`: 在 /settings/users 页面实测发现，页面标题为 "Settings: Users"，顶部显示 "Users (44)"（当时用户数为 44）。表格包含 User Account Notifications、User Avatar、Name、Username、Admin、Email、Email Verification、Last login、Edit User 等列。每行展示一个用户的完整信息，Admin 状态用绿色对勾/灰色表示，Email Verification 状态用绿色对勾/红色禁止符号/灰色表示。

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 查看实例用户列表_正向 | admin | 1. 当前用户已以管理员身份登录系统。 2. 已成功导航至 "Settings: Users" 页面（/settings/users）。 管理员已通过本地登录或 SSO 登录，并访问 /settings/users 页面。 | 1. 管理员登录后点击顶部导航中的 "Settings: Users"。<br>2. 观察页面加载完成后的用户列表表格。<br>1. 从其他页面（如 Dashboard）点击侧边栏的 "Settings"。<br>2. 在 Settings 页面中选择 "Users" 标签或链接。<br>1. 在浏览器地址栏输入 /settings/users 并回车。<br>1. 管理员登录后，点击顶部导航中的 "Settings: Users"（或直接访问 /settings/users）。<br>2. 观察页面标题、用户数量、表格列和内容。<br>1. 在浏览器地址栏直接输入 https://demo.4gaboards.com/settings/users 并回车。 | 1. 页面标题显示为 "Settings: Users"。<br>2. 表格包含列：User Account Notifications、User Avatar、Name、Username、Admin、Email、Email Verification、Last login、Edit User。<br>3. 每行展示一个用户的完整信息。<br>4. 页面顶部显示 "Users (N)" 并展示实际用户数。<br>1. 页面正确加载并显示用户列表。<br>2. 列表内容与直接访问 /settings/users 一致。<br>1. 页面加载成功，列表正常显示，标题与导航入口一致。<br>1. 页面标题显示为 "Settings: Users"。<br>2. 页面顶部显示 "Users (N)"，N 为当前实例中的总用户数。<br>3. 表格包含列：User Account Notifications、User Avatar、Name、Username、Admin、Email、Email Verification、Last login、Edit User。<br>4. 每行展示一个用户的完整信息，包括头像、名称、邮箱、管理员状态（绿色对勾表示是，灰色表示否）、邮箱验证状态（绿色对勾表示已验证，红色禁止符号表示未验证，灰色表示空）。<br>5. 表格数据加载完整，无缺失行或列。<br>1. 页面正常加载，显示与用户列表相同的内容。<br>2. 若未登录或会话过期，重定向至登录页面。 | `依据通用经验`: 管理员查看用户列表场景基于通用后台用户管理设计模式补充。KG 中未提供具体文档来源，docs/For_Users/settings.md 未覆盖实例管理功能。<br>`依据通用经验`: 管理员查看用户列表场景基于通用后台用户管理设计模式补充。KG 中未提供具体文档来源，docs/For_Users/settings.md 未覆盖实例管理功能。<br>`依据通用经验`: 权限控制、未登录拦截属于通用后台安全规则。 |
| 查看实例用户列表_反向 | admin | 1. 当前用户已以管理员身份登录系统。 2. 已成功导航至 "Settings: Users" 页面（/settings/users）。 管理员已通过本地登录或 SSO 登录，并访问 /settings/users 页面。 | 1. 访问 Users 页面，确保实例中只有管理员自己一个用户。<br>1. 以普通用户身份登录。<br>2. 尝试访问 /settings/users。<br>1. 退出登录状态。<br>2. 在浏览器地址栏输入 /settings/users 并回车。<br>1. 进入 Users 页面，观察页面在数据量较大时的加载表现。<br>1. 使用非管理员账号登录。<br>2. 尝试访问 /settings/users 页面。<br>1. 清除浏览器会话或打开无痕窗口。<br>2. 直接访问 /settings/users。 | 1. 表格仅显示1行数据。<br>2. 分页控件（First / Previous / Next / Last Page）处于禁用状态。<br>3. 页面顶部显示 "Users (1)"。<br>1. 页面拒绝访问，返回 403 错误或被重定向到无权访问页面。<br>2. 不显示用户列表及任何敏感数据。<br>1. 页面重定向到登录页面。<br>2. 未展示任何用户数据。<br>1. 页面加载时间合理（如 3 秒内完成）。<br>2. 列表分页或滚动加载正常，无卡顿或浏览器无响应。<br>1. 页面拒绝访问，显示 403 Forbidden 或重定向至首页/错误页面。<br>2. 不暴露用户列表数据。<br>1. 页面重定向至登录页面。<br>2. 不暴露任何用户列表数据。 | `依据通用经验`: 管理员查看用户列表场景基于通用后台用户管理设计模式补充。KG 中未提供具体文档来源，docs/For_Users/settings.md 未覆盖实例管理功能。<br>`依据通用经验`: 管理员查看用户列表场景基于通用后台用户管理设计模式补充。KG 中未提供具体文档来源，docs/For_Users/settings.md 未覆盖实例管理功能。<br>`依据通用经验`: 权限控制、未登录拦截属于通用后台安全规则。 |
