# 使用 GitHub 登录
by: case_designer, case_prospector
功能点编码: fc-account-sso-github

## 关联功能
- 编码: fc-account-sso-github
- 模块: 登录与注册
- 依赖前置功能点: 无

## 前置条件
- 浏览器可访问 https://demo.4gaboards.com/
- 用户未登录
1. 4ga Boards 实例已启用并配置了 GitHub SSO 登录。
2. 用户拥有有效的 GitHub 账号。
3. 用户处于 /login 页面，页面显示 "Continue with GitHub" 按钮。

## 用例列表

### 正常 GitHub SSO 登录 [正向]
步骤:
1. 访问 4ga Boards 实例的 /login 页面。
2. 点击 "Continue with GitHub" 按钮。
3. 浏览器跳转至 GitHub 授权页面。
4. 在 GitHub 页面输入有效的 GitHub 凭据并登录（如未登录）。
5. 确认授权 4ga Boards 访问所需的 GitHub 账号信息。
6. 授权完成后，浏览器跳转回 4ga Boards。

预期:
1. 成功跳转至 GitHub OAuth 授权页面。
2. 授权成功后，浏览器重定向回 4ga Boards。
3. 若该 GitHub 账号未绑定过 4ga Boards 账号，系统自动创建新账号并登录。
4. 若该 GitHub 账号已绑定，直接登录对应现有账号。
5. 最终进入 Dashboard，显示用户项目与看板。

### 已绑定的 GitHub 账号再次登录 [替代]
步骤:
1. 用户此前已通过 GitHub SSO 注册/登录过 4ga Boards。
2. 退出登录后，再次访问 /login 页面。
3. 点击 "Continue with GitHub" 按钮。
4. 在 GitHub 端完成授权（如仍保持登录则直接授权）。

预期:
1. 直接登录至已存在的 4ga Boards 账号。
2. 进入 Dashboard，显示该用户已有的项目和看板数据。
3. 未创建重复账号。

### 授权过程中取消 [负向]
步骤:
1. 访问 /login 页面，点击 "Continue with GitHub"。
2. 浏览器跳转至 GitHub 授权页面。
3. 在 GitHub 页面点击 "Cancel" 或关闭授权窗口/浏览器返回。

预期:
1. 用户返回到 4ga Boards 的 /login 页面。
2. 系统未创建新账号，未登录。
3. 页面显示通用提示信息（如 "Login cancelled" 或保持静默）。

### GitHub 账号未授权应用 [负向]
步骤:
1. 访问 /login 页面，点击 "Continue with GitHub"。
2. 在 GitHub 授权页面拒绝授予 4ga Boards 所需权限。

预期:
1. 用户返回到 4ga Boards 的 /login 页面。
2. 登录失败，系统提示授权被拒绝。
3. 未创建账号，未登录。

### GitHub 服务不可用 [负向]
步骤:
1. 访问 /login 页面，点击 "Continue with GitHub"。
2. GitHub OAuth 服务暂时不可用或网络中断。

预期:
1. 页面跳转失败或超时。
2. 4ga Boards 显示错误提示（如 "GitHub login unavailable, please try again later"）。
3. 未登录，用户可重新尝试或选择本地登录。

### 登录页点击 GitHub SSO [正向]
步骤:
1. 访问 /login
2. 点击 "Continue with GitHub" 按钮

预期:
1. 页面重定向至 GitHub OAuth 授权页
2. URL 包含 client_id、redirect_uri、scope 等 OAuth 参数
3. 页面显示 "Sign in to GitHub to continue to 4ga Boards"

### 注册页点击 GitHub SSO [替代]
步骤:
1. 访问 /register
2. 点击 "Continue with GitHub" 按钮

预期:
1. 页面重定向至 GitHub OAuth 授权页
2. URL 包含 OAuth 参数
3. 页面显示 "Sign in to GitHub to continue to 4ga Boards"

### 取消 GitHub 授权 [边界]
步骤:
1. 在 /login 点击 "Continue with GitHub"
2. 在 GitHub 授权页点击取消或返回

预期:
1. 页面返回 4ga Boards 登录页
2. 用户未登录

## 来源依据
- `docs/Getting_Started/account.md#SSO sign-in`: "If you/your organization have enabled SSO sign-in you can register using your Google account (currently, only Google SSO is supported)."
- `依据通用经验`: 授权取消、权限拒绝、服务不可用是 SSO 登录的典型异常场景。
- **注**: 功能点账本中存在本功能点，但用户文档声明仅支持 Google SSO。两者存在不一致，建议实测验证。
- `依据实测观察`: 点击 Continue with GitHub 后跳转至 github.com/login/oauth/authorize
- `依据实测观察`: URL 包含 client_id=Iv23liM1cwDNhSGtQZPj、redirect_uri=https://oidcproxy.4gaboards.com/callback、scope=openid+profile+email+user:email
- `依据通用经验`: OAuth 授权取消后应返回原应用登录页

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 使用 GitHub 登录_正向 | account | - 浏览器可访问 https://demo.4gaboards.com/ - 用户未登录 1. 4ga Boards 实例已启用并配置了 GitHub SSO 登录。 2. 用户拥有有效的 GitHub 账号。 3. 用户处于 /login 页面，页面显示 "Continue with GitHub" 按钮。 | 1. 访问 4ga Boards 实例的 /login 页面。<br>2. 点击 "Continue with GitHub" 按钮。<br>3. 浏览器跳转至 GitHub 授权页面。<br>4. 在 GitHub 页面输入有效的 GitHub 凭据并登录（如未登录）。<br>5. 确认授权 4ga Boards 访问所需的 GitHub 账号信息。<br>6. 授权完成后，浏览器跳转回 4ga Boards。<br>1. 用户此前已通过 GitHub SSO 注册/登录过 4ga Boards。<br>2. 退出登录后，再次访问 /login 页面。<br>3. 点击 "Continue with GitHub" 按钮。<br>4. 在 GitHub 端完成授权（如仍保持登录则直接授权）。<br>1. 访问 /login<br>2. 点击 "Continue with GitHub" 按钮<br>1. 访问 /register<br>2. 点击 "Continue with GitHub" 按钮 | 1. 成功跳转至 GitHub OAuth 授权页面。<br>2. 授权成功后，浏览器重定向回 4ga Boards。<br>3. 若该 GitHub 账号未绑定过 4ga Boards 账号，系统自动创建新账号并登录。<br>4. 若该 GitHub 账号已绑定，直接登录对应现有账号。<br>5. 最终进入 Dashboard，显示用户项目与看板。<br>1. 直接登录至已存在的 4ga Boards 账号。<br>2. 进入 Dashboard，显示该用户已有的项目和看板数据。<br>3. 未创建重复账号。<br>1. 页面重定向至 GitHub OAuth 授权页<br>2. URL 包含 client_id、redirect_uri、scope 等 OAuth 参数<br>3. 页面显示 "Sign in to GitHub to continue to 4ga Boards"<br>1. 页面重定向至 GitHub OAuth 授权页<br>2. URL 包含 OAuth 参数<br>3. 页面显示 "Sign in to GitHub to continue to 4ga Boards" | `docs/Getting_Started/account.md#SSO sign-in`: "If you/your organization have enabled SSO sign-in you can register using your Google account (currently, only Google SSO is supported)."<br>`依据通用经验`: 授权取消、权限拒绝、服务不可用是 SSO 登录的典型异常场景。<br>`依据通用经验`: OAuth 授权取消后应返回原应用登录页 |
| 使用 GitHub 登录_反向 | account | - 浏览器可访问 https://demo.4gaboards.com/ - 用户未登录 1. 4ga Boards 实例已启用并配置了 GitHub SSO 登录。 2. 用户拥有有效的 GitHub 账号。 3. 用户处于 /login 页面，页面显示 "Continue with GitHub" 按钮。 | 1. 访问 /login 页面，点击 "Continue with GitHub"。<br>2. 浏览器跳转至 GitHub 授权页面。<br>3. 在 GitHub 页面点击 "Cancel" 或关闭授权窗口/浏览器返回。<br>1. 访问 /login 页面，点击 "Continue with GitHub"。<br>2. 在 GitHub 授权页面拒绝授予 4ga Boards 所需权限。<br>1. 访问 /login 页面，点击 "Continue with GitHub"。<br>2. GitHub OAuth 服务暂时不可用或网络中断。<br>1. 在 /login 点击 "Continue with GitHub"<br>2. 在 GitHub 授权页点击取消或返回 | 1. 用户返回到 4ga Boards 的 /login 页面。<br>2. 系统未创建新账号，未登录。<br>3. 页面显示通用提示信息（如 "Login cancelled" 或保持静默）。<br>1. 用户返回到 4ga Boards 的 /login 页面。<br>2. 登录失败，系统提示授权被拒绝。<br>3. 未创建账号，未登录。<br>1. 页面跳转失败或超时。<br>2. 4ga Boards 显示错误提示（如 "GitHub login unavailable, please try again later"）。<br>3. 未登录，用户可重新尝试或选择本地登录。<br>1. 页面返回 4ga Boards 登录页<br>2. 用户未登录 | `docs/Getting_Started/account.md#SSO sign-in`: "If you/your organization have enabled SSO sign-in you can register using your Google account (currently, only Google SSO is supported)."<br>`依据通用经验`: 授权取消、权限拒绝、服务不可用是 SSO 登录的典型异常场景。<br>`依据通用经验`: OAuth 授权取消后应返回原应用登录页 |
