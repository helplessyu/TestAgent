# 使用 Google SSO 注册/登录
by: case_designer, case_prospector
功能点编码: gs-account-sso-google

## 关联功能
- 编码: gs-account-sso-google
- 模块: Getting Started
- 依赖前置功能点: 无

## 前置条件
- 实例管理员未禁用 SSO 注册（ssoRegistrationEnabled=true）
- 未登录状态，可访问 demo.4gaboards.com
用户拥有有效的 Google 账号；实例管理员已启用 Google SSO 登录功能。

## 用例列表

### 通过 Google SSO 成功注册并登录 [正向]
步骤:
1. 访问 4ga Boards 实例登录页 /login
2. 点击 "Continue with Google" 按钮
3. 在 Google 授权页面选择目标 Google 账号
4. 完成 Google 授权

预期:
1. 页面跳转至 Google OAuth 授权页
2. Google 账号选择/确认界面显示
3. 授权成功后系统自动创建账号（首次）或直接登录（已注册）
4. 页面重定向至应用首页，用户处于登录状态

### 从注册页使用 Google SSO [替代]
步骤:
1. 访问注册页面
2. 点击 "Continue with Google" 按钮

预期:
1. 页面跳转至 Google 授权流程
2. 授权成功后自动完成注册并登录

### Google 授权中途取消 [边界]
步骤:
1. 在登录页点击 "Continue with Google"
2. 在 Google 授权弹窗中点击取消或关闭窗口

预期:
1. 页面返回 4ga Boards 登录/注册页
2. 用户未登录，系统不报错或显示友好的取消提示

### 实例未启用 Google SSO [负向]
步骤:
1. 管理员禁用实例注册功能或 SSO 配置
2. 用户访问登录页

预期:
1. 登录页不显示 "Continue with Google" 按钮
2. 或用户点击后系统提示 SSO 登录不可用

### 授权回调网络中断 [负向]
步骤:
1. 点击 Continue with Google
2. 在 Google 完成账号选择和授权
3. 回调至应用时网络连接中断

预期:
1. 系统显示连接中断或登录失败提示
2. 用户未成功登录，停留在登录页

### Google 账号拒绝授权 [负向]
步骤:
1. 点击 Continue with Google
2. 在 Google 授权页选择拒绝授予权限的账号或主动拒绝权限

预期:
1. Google 返回授权被拒绝
2. 系统返回登录页，显示授权失败提示

### 点击 Continue with Google 跳转至 Google OAuth [正向]
步骤:
1. 访问 https://demo.4gaboards.com/，页面重定向至登录页
2. 点击 "Continue with Google" 按钮

预期:
1. 浏览器地址栏跳转至 Google 账号 OAuth 登录页（accounts.google.com）
2. URL 中包含 client_id、redirect_uri=https://oidcproxy.4gaboards.com/callback、scope=openid+profile+email 等参数
3. 页面标题为 "Sign in - Google Accounts"

### 通过 Microsoft SSO 登录/注册 [替代]
步骤:
1. 在登录页或注册页点击 "Continue with Microsoft" 按钮

预期:
1. 页面跳转至 Microsoft OAuth 授权页
2. URL 中包含 4ga Boards 相关的 client_id 与 redirect_uri 参数

### 通过 GitHub SSO 登录/注册 [替代]
步骤:
1. 在登录页或注册页点击 "Continue with GitHub" 按钮

预期:
1. 页面跳转至 GitHub OAuth 授权页
2. URL 中包含 4ga Boards 相关的 client_id 与 redirect_uri 参数

### 在 Google OAuth 页面取消授权 [负向]
步骤:
1. 在登录页点击 "Continue with Google"
2. 在 Google OAuth 页面点击取消或关闭浏览器标签页
3. 返回 4ga Boards 登录页

预期:
1. 浏览器未获得 4ga Boards 的登录态
2. 返回登录页后仍处于未登录状态
3. 没有错误提示或出现适当的取消提示

### 使用未授权域名下的 Google 账号尝试登录 [负向]
步骤:
1. 在登录页点击 "Continue with Google"
2. 在 Google OAuth 页面输入并提交一个有效 Google 账号
3. 若实例配置了域名白名单且该账号不在白名单内

预期:
1. Google 侧或 4ga Boards 回调后拒绝登录
2. 页面返回登录页并显示权限不足或未授权域名提示
3. 未生成 4ga Boards 会话

## 来源依据
- `docs/Getting_Started/account.md#Installation and creating an account`: "If you/your organization have enabled SSO sign-in you can register using your Google account (currently, only Google SSO is supported)."
- `docs/Getting_Started/account.md#Installation and creating an account`: "If you cannot register with both methods, it means the administrator of your instance disabled the registration. Ask your administrator to add you manually."
- `依据通用经验`: 网络中断、账号状态异常、拒绝授权属于通用 SSO 异常场景
- `依据实测观察`: 登录页与注册页均展示 Continue with Google / Microsoft / GitHub 三个 SSO 按钮，点击 Continue with Google 后跳转至 accounts.google.com，client_id 为 470672482817-dn2of7udpl80971ec59qenv5v4teb0dr.apps.googleusercontent.com，redirect_uri 为 https://oidcproxy.4gaboards.com/callback
- `依据通用经验`: OAuth 取消与未授权账号为典型异常场景

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 使用 Google SSO 注册/登录_正向 | getting_started | - 实例管理员未禁用 SSO 注册（ssoRegistrationEnabled=true） - 未登录状态，可访问 demo.4gaboards.com 用户拥有有效的 Google 账号；实例管理员已启用 Google SSO 登录功能。 | 1. 访问 4ga Boards 实例登录页 /login<br>2. 点击 "Continue with Google" 按钮<br>3. 在 Google 授权页面选择目标 Google 账号<br>4. 完成 Google 授权<br>1. 访问注册页面<br>2. 点击 "Continue with Google" 按钮<br>1. 访问 https://demo.4gaboards.com/，页面重定向至登录页<br>2. 点击 "Continue with Google" 按钮<br>1. 在登录页或注册页点击 "Continue with Microsoft" 按钮<br>1. 在登录页或注册页点击 "Continue with GitHub" 按钮 | 1. 页面跳转至 Google OAuth 授权页<br>2. Google 账号选择/确认界面显示<br>3. 授权成功后系统自动创建账号（首次）或直接登录（已注册）<br>4. 页面重定向至应用首页，用户处于登录状态<br>1. 页面跳转至 Google 授权流程<br>2. 授权成功后自动完成注册并登录<br>1. 浏览器地址栏跳转至 Google 账号 OAuth 登录页（accounts.google.com）<br>2. URL 中包含 client_id、redirect_uri=https://oidcproxy.4gaboards.com/callback、scope=openid+profile+email 等参数<br>3. 页面标题为 "Sign in - Google Accounts"<br>1. 页面跳转至 Microsoft OAuth 授权页<br>2. URL 中包含 4ga Boards 相关的 client_id 与 redirect_uri 参数<br>1. 页面跳转至 GitHub OAuth 授权页<br>2. URL 中包含 4ga Boards 相关的 client_id 与 redirect_uri 参数 | `docs/Getting_Started/account.md#Installation and creating an account`: "If you/your organization have enabled SSO sign-in you can register using your Google account (currently, only Google SSO is supported)."<br>`docs/Getting_Started/account.md#Installation and creating an account`: "If you cannot register with both methods, it means the administrator of your instance disabled the registration. Ask your administrator to add you manually."<br>`依据通用经验`: 网络中断、账号状态异常、拒绝授权属于通用 SSO 异常场景<br>`依据通用经验`: OAuth 取消与未授权账号为典型异常场景 |
| 使用 Google SSO 注册/登录_反向 | getting_started | - 实例管理员未禁用 SSO 注册（ssoRegistrationEnabled=true） - 未登录状态，可访问 demo.4gaboards.com 用户拥有有效的 Google 账号；实例管理员已启用 Google SSO 登录功能。 | 1. 在登录页点击 "Continue with Google"<br>2. 在 Google 授权弹窗中点击取消或关闭窗口<br>1. 管理员禁用实例注册功能或 SSO 配置<br>2. 用户访问登录页<br>1. 点击 Continue with Google<br>2. 在 Google 完成账号选择和授权<br>3. 回调至应用时网络连接中断<br>1. 点击 Continue with Google<br>2. 在 Google 授权页选择拒绝授予权限的账号或主动拒绝权限<br>1. 在登录页点击 "Continue with Google"<br>2. 在 Google OAuth 页面点击取消或关闭浏览器标签页<br>3. 返回 4ga Boards 登录页<br>1. 在登录页点击 "Continue with Google"<br>2. 在 Google OAuth 页面输入并提交一个有效 Google 账号<br>3. 若实例配置了域名白名单且该账号不在白名单内 | 1. 页面返回 4ga Boards 登录/注册页<br>2. 用户未登录，系统不报错或显示友好的取消提示<br>1. 登录页不显示 "Continue with Google" 按钮<br>2. 或用户点击后系统提示 SSO 登录不可用<br>1. 系统显示连接中断或登录失败提示<br>2. 用户未成功登录，停留在登录页<br>1. Google 返回授权被拒绝<br>2. 系统返回登录页，显示授权失败提示<br>1. 浏览器未获得 4ga Boards 的登录态<br>2. 返回登录页后仍处于未登录状态<br>3. 没有错误提示或出现适当的取消提示<br>1. Google 侧或 4ga Boards 回调后拒绝登录<br>2. 页面返回登录页并显示权限不足或未授权域名提示<br>3. 未生成 4ga Boards 会话 | `docs/Getting_Started/account.md#Installation and creating an account`: "If you/your organization have enabled SSO sign-in you can register using your Google account (currently, only Google SSO is supported)."<br>`docs/Getting_Started/account.md#Installation and creating an account`: "If you cannot register with both methods, it means the administrator of your instance disabled the registration. Ask your administrator to add you manually."<br>`依据通用经验`: 网络中断、账号状态异常、拒绝授权属于通用 SSO 异常场景<br>`依据通用经验`: OAuth 取消与未授权账号为典型异常场景 |
