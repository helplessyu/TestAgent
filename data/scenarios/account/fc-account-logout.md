# 退出登录
by: case_designer, case_prospector
功能点编码: fc-account-logout

## 关联功能
- 编码: fc-account-logout
- 模块: 登录与注册
- 依赖前置功能点: fc-account-local-login

## 前置条件
- 浏览器可访问 https://demo.4gaboards.com/
- 用户已登录
1. 用户已成功登录系统（通过本地登录或 SSO 登录）。
2. 页面处于已登录状态，顶部导航栏显示用户头像/用户名。

## 用例列表

### 正常退出登录 [正向] ✅ 通过
步骤:
1. 用户已登录并处于任意页面（如 Dashboard）。
2. 点击顶部导航栏的用户头像，展开下拉菜单。
3. 在下拉菜单中点击 "Log Out" 选项。

预期:
1. 系统成功执行退出操作。
2. 页面重定向至 /login 登录页面。
3. 顶部导航栏不再显示用户头像/用户名，恢复为未登录状态。
4. 用户会话被清除，无法在未重新登录的情况下访问受保护页面。

证据: sessions/session_20260911_062341_m6ss/account/fc-account-logout/scenario1_profile_dialog.png, scenario1_after_logout.png

### 退出后访问受保护页面 [边界] ✅ 通过
步骤:
1. 用户正常退出登录，当前页面已跳转至 /login。
2. 在浏览器地址栏直接输入一个需登录才能访问的页面 URL（如某项目的看板地址 /boards/xxx）。
3. 按回车键访问该地址。

预期:
1. 系统检测到用户未登录。
2. 页面被重定向至 /login 登录页面。
3. 未展示任何需登录才能查看的敏感数据。

证据: sessions/session_20260911_062341_m6ss/account/fc-account-logout/scenario2_redirect_to_login.png

### 未登录状态下尝试退出 [负向] ✅ 通过
步骤:
1. 用户处于未登录状态，当前在 /login 页面。
2. 尝试通过直接构造 URL 或浏览器回退到之前已登录状态的页面。
3. 尝试触发退出操作。

预期:
1. 系统检测到当前无有效会话，不进行任何退出操作。
2. 页面保持在 /login 或重定向至 /login。
3. 不报错、不崩溃，用户体验正常。

证据: sessions/session_20260911_062341_m6ss/account/fc-account-logout/scenario3_unauthenticated.png

### 会话过期后用户未感知 [负向] ✅ 通过
步骤:
1. 用户已登录并停留在某页面，但会话因超时而过期（或被服务端清除）。
2. 用户尝试刷新当前页面或点击页面内某功能按钮。

预期:
1. 系统检测到会话已失效。
2. 页面被重定向至 /login，要求用户重新登录。
3. 未残留已过期会话的敏感数据在页面上。

证据: sessions/session_20260911_062341_m6ss/account/fc-account-logout/scenario4_session_expired.png

### 正常退出登录 [正向] （来自 case_prospector） ✅ 通过
步骤:
1. 登录后进入 Dashboard
2. 点击顶部导航栏用户头像按钮
3. 在下拉菜单中点击 "Log Out"

预期:
1. 页面跳转至 /login
2. API 通过 WebSocket 发送 delete 请求注销 access token
3. 本地 token 被清除

证据: 同场景 1（scenario1_profile_dialog.png, scenario1_after_logout.png）

### 直接访问 /logout [边界] ✅ 通过
步骤:
1. 在浏览器地址栏直接输入 https://demo.4gaboards.com/logout
2. 按回车访问

预期:
1. 页面显示 "Page Not Found"
2. 无报错或异常跳转

### 退出后访问受保护页面 [负向] ✅ 通过
步骤:
1. 正常退出登录
2. 在浏览器地址栏输入 https://demo.4gaboards.com/
3. 按回车访问

预期:
1. 页面自动重定向至 /login
2. Dashboard 内容不可见
3. 系统提示未登录或自动跳回登录页

证据: 同场景 2（scenario2_redirect_to_login.png）

## 来源依据
- `docs/Getting_Started/account.md#Installation and creating an account`: "To do this, simply go to the web adress of your 4ga Boards."
- `依据通用经验`: 退出后访问受保护页面、未登录状态下退出、会话过期是典型的边界与负向场景。
- `依据实测观察`: 点击顶部头像按钮弹出 Profile 对话框，内含 Log Out 按钮
- `依据实测观察`: 点击 Log Out 后页面跳转至 /login，WebSocket 发送 delete 请求
- `依据实测观察`: 直接访问 /logout 返回 Page Not Found
- `依据实测观察`: 退出后访问 / 自动重定向至 /login

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 退出登录_正向 | account | - 浏览器可访问 https://demo.4gaboards.com/ - 用户已登录 1. 用户已成功登录系统（通过本地登录或 SSO 登录）。 2. 页面处于已登录状态，顶部导航栏显示用户头像/用户名。 | 1. 用户已登录并处于任意页面（如 Dashboard）。<br>2. 点击顶部导航栏的用户头像，展开下拉菜单。<br>3. 在下拉菜单中点击 "Log Out" 选项。<br>1. 登录后进入 Dashboard<br>2. 点击顶部导航栏用户头像按钮<br>3. 在下拉菜单中点击 "Log Out" | 1. 系统成功执行退出操作。<br>2. 页面重定向至 /login 登录页面。<br>3. 顶部导航栏不再显示用户头像/用户名，恢复为未登录状态。<br>4. 用户会话被清除，无法在未重新登录的情况下访问受保护页面。<br>1. 页面跳转至 /login<br>2. API 通过 WebSocket 发送 delete 请求注销 access token<br>3. 本地 token 被清除 | `docs/Getting_Started/account.md#Installation and creating an account`: "To do this, simply go to the web adress of your 4ga Boards."<br>`依据通用经验`: 退出后访问受保护页面、未登录状态下退出、会话过期是典型的边界与负向场景。 |
| 退出登录_反向 | account | - 浏览器可访问 https://demo.4gaboards.com/ - 用户已登录 1. 用户已成功登录系统（通过本地登录或 SSO 登录）。 2. 页面处于已登录状态，顶部导航栏显示用户头像/用户名。 | 1. 用户正常退出登录，当前页面已跳转至 /login。<br>2. 在浏览器地址栏直接输入一个需登录才能访问的页面 URL（如某项目的看板地址 /boards/xxx）。<br>3. 按回车键访问该地址。<br>1. 用户处于未登录状态，当前在 /login 页面。<br>2. 尝试通过直接构造 URL 或浏览器回退到之前已登录状态的页面。<br>3. 尝试触发退出操作。<br>1. 用户已登录并停留在某页面，但会话因超时而过期（或被服务端清除）。<br>2. 用户尝试刷新当前页面或点击页面内某功能按钮。<br>1. 在浏览器地址栏直接输入 https://demo.4gaboards.com/logout<br>2. 按回车访问<br>1. 正常退出登录<br>2. 在浏览器地址栏输入 https://demo.4gaboards.com/<br>3. 按回车访问 | 1. 系统检测到用户未登录。<br>2. 页面被重定向至 /login 登录页面。<br>3. 未展示任何需登录才能查看的敏感数据。<br>1. 系统检测到当前无有效会话，不进行任何退出操作。<br>2. 页面保持在 /login 或重定向至 /login。<br>3. 不报错、不崩溃，用户体验正常。<br>1. 系统检测到会话已失效。<br>2. 页面被重定向至 /login，要求用户重新登录。<br>3. 未残留已过期会话的敏感数据在页面上。<br>1. 页面显示 "Page Not Found"<br>2. 无报错或异常跳转<br>1. 页面自动重定向至 /login<br>2. Dashboard 内容不可见<br>3. 系统提示未登录或自动跳回登录页 | `docs/Getting_Started/account.md#Installation and creating an account`: "To do this, simply go to the web adress of your 4ga Boards."<br>`依据通用经验`: 退出后访问受保护页面、未登录状态下退出、会话过期是典型的边界与负向场景。 |
