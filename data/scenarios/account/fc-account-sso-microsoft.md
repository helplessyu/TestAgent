# 使用 Microsoft 登录
by: case_designer, case_prospector
功能点编码: fc-account-sso-microsoft

## 关联功能
- 编码: fc-account-sso-microsoft
- 模块: 登录与注册
- 依赖前置功能点: 无

## 前置条件
- 浏览器可访问 https://demo.4gaboards.com/
- 用户未登录
1. 4ga Boards 实例已启用并配置了 Microsoft SSO 登录。
2. 用户拥有有效的 Microsoft 账号（个人或组织账号）。
3. 用户处于 /login 页面，页面显示 "Continue with Microsoft" 按钮。

## 用例列表

### 正常 Microsoft SSO 登录 [正向]
步骤:
1. 访问 4ga Boards 实例的 /login 页面。
2. 点击 "Continue with Microsoft" 按钮。
3. 浏览器跳转至 Microsoft 授权页面（Microsoft 标识平台登录页）。
4. 在 Microsoft 页面输入有效的 Microsoft 凭据并登录（如未登录）。
5. 确认授权 4ga Boards 访问所需的 Microsoft 账号信息。
6. 授权完成后，浏览器跳转回 4ga Boards。

预期:
1. 成功跳转至 Microsoft OAuth 授权页面。
2. 授权成功后，浏览器重定向回 4ga Boards。
3. 若该 Microsoft 账号未绑定过 4ga Boards 账号，系统自动创建新账号并登录。
4. 若该 Microsoft 账号已绑定，直接登录对应现有账号。
5. 最终进入 Dashboard，显示用户项目与看板。

**执行结果: 受阻 (BLOCKED)**
- 成功跳转至 Microsoft OAuth 授权页面（验证通过）
- 完整登录流程需要真实的 Microsoft 凭据
- 无法验证账号绑定逻辑和 Dashboard 跳转

**截图证据**: `../../sessions/session_20260911_062341_m6ss/account/fc-account-sso-microsoft/microsoft_auth_signin.png`

### 已绑定的 Microsoft 账号再次登录 [替代]
步骤:
1. 用户此前已通过 Microsoft SSO 注册/登录过 4ga Boards。
2. 退出登录后，再次访问 /login 页面。
3. 点击 "Continue with Microsoft" 按钮。
4. 在 Microsoft 端完成授权（如仍保持登录则直接授权）。

预期:
1. 直接登录至已存在的 4ga Boards 账号。
2. 进入 Dashboard，显示该用户已有的项目和看板数据。
3. 未创建重复账号。

**执行结果: 受阻 (BLOCKED)**
- 需要已绑定的 Microsoft 账号才能完成测试
- 无法验证账号重复检查逻辑
- 需要真实凭据进行端到端验证

### 授权过程中取消 [负向]
步骤:
1. 访问 /login 页面，点击 "Continue with Microsoft"。
2. 浏览器跳转至 Microsoft 授权页面。
3. 在 Microsoft 页面点击 "Cancel" 或关闭授权窗口/浏览器返回。

预期:
1. 用户返回到 4ga Boards 的 /login 页面。
2. 系统未创建新账号，未登录。
3. 页面显示通用提示信息（如 "Login cancelled" 或保持静默）。

**执行结果: 失败 (BUG-001)**
- Microsoft 页面无显式 Cancel 按钮
- 浏览器后退导致空白页 (about:blank)
- 模拟 error 回调返回 404 错误

**缺陷发现**: OAuth callback 路由无法处理 error 参数（BUG-001）

**证据**: `../../sessions/session_20260911_062341_m6ss/account/fc-account-sso-microsoft/callback_404_error.png`

---

### Microsoft 账号未授权应用 [负向]
步骤:
1. 访问 /login 页面，点击 "Continue with Microsoft"。
2. 在 Microsoft 授权页面拒绝授予 4ga Boards 所需权限。

预期:
1. 用户返回到 4ga Boards 的 /login 页面。
2. 登录失败，系统提示授权被拒绝。
3. 未创建账号，未登录。

**执行结果: 受阻 (BLOCKED)**
- 需要真实 Microsoft 账号登录并触发授权拒绝
- 无法在演示环境模拟此场景

**已知缺陷**: 根据场景3的测试结果，OAuth callback 无法处理 error 参数（BUG-001）

---

### Microsoft 服务不可用 [负向]
步骤:
1. 访问 /login 页面，点击 "Continue with Microsoft"。
2. Microsoft OAuth 服务暂时不可用或网络中断。

预期:
1. 页面跳转失败或超时。
2. 4ga Boards 显示错误提示（如 "Microsoft login unavailable, please try again later"）。
3. 未登录，用户可重新尝试或选择本地登录。

**执行结果: 受阻 (BLOCKED)**
- 无法模拟 Microsoft OAuth 服务不可用的场景
- 需要网络层面的故障注入能力

### 登录页点击 Microsoft SSO [正向]
步骤:
1. 访问 /login
2. 点击 "Continue with Microsoft" 按钮

预期:
1. 页面重定向至 Microsoft OAuth2 授权页
2. URL 包含 client_id、redirect_uri、scope 等 OAuth 参数
3. 页面显示 "Trying to sign you in"

**执行结果: 通过**
- 页面成功跳转至 Microsoft OAuth2 授权页
- URL 包含所有 OAuth 参数：client_id, redirect_uri, scope, kc_idp_hint
- 页面显示 Microsoft 登录表单（Sign in）

**证据**: `../../sessions/session_20260911_062341_m6ss/account/fc-account-sso-microsoft/microsoft_oauth_params.png`

**截图**: ![证据](../../sessions/session_20260911_062341_m6ss/account/fc-account-sso-microsoft/microsoft_oauth_params.png)

### 注册页点击 Microsoft SSO [替代]
步骤:
1. 访问 /register
2. 点击 "Continue with Microsoft" 按钮

预期:
1. 页面重定向至 Microsoft OAuth2 授权页
2. URL 包含 OAuth 参数
3. 页面显示 "Trying to sign you in"

**执行结果: 通过**
- 页面成功跳转至 Microsoft OAuth2 授权页
- URL 包含 OAuth 参数（与登录页相同）
- 页面显示 Microsoft 登录表单（Sign in）

**证据**: `../../sessions/session_20260911_062341_m6ss/account/fc-account-sso-microsoft/microsoft_auth_page_2.png`

**截图**: ![证据](../../sessions/session_20260911_062341_m6ss/account/fc-account-sso-microsoft/microsoft_auth_page_2.png)

### 取消 Microsoft 授权 [边界]
步骤:
1. 在 /login 点击 "Continue with Microsoft"
2. 在 Microsoft 授权页点击取消或返回

预期:
1. 页面返回 4ga Boards 登录页
2. 用户未登录

**执行结果: 受阻 (BLOCKED)**
- 浏览器后退按钮导致页面变为空白（about:blank）
- Microsoft 页面无显式 Cancel 按钮
- 无法验证回调处理

**失败原因**: Microsoft OAuth 页面通过 JavaScript 重定向，浏览器历史记录无法正确回退。用户需要在 Microsoft 页面点击取消按钮或关闭窗口。

**证据**: `../../sessions/session_20260911_062341_m6ss/account/fc-account-sso-microsoft/after_back_cancel.png`

**截图**: ![证据](../../sessions/session_20260911_062341_m6ss/account/fc-account-sso-microsoft/after_back_cancel.png)

## 来源依据
- `docs/Getting_Started/account.md#SSO sign-in`: "If you/your organization have enabled SSO sign-in you can register using your Google account (currently, only Google SSO is supported)."
- `依据通用经验`: 授权取消、权限拒绝、服务不可用是 SSO 登录的典型异常场景。
- **注**: 功能点账本中存在本功能点，但用户文档声明仅支持 Google SSO。两者存在不一致，建议实测验证。
- `依据实测观察`: 点击 Continue with Microsoft 后跳转至 login.microsoftonline.com/common/oauth2/v2.0/authorize
- `依据实测观察`: URL 包含 client_id=f4dc3f7d-bb47-4a16-a122-ba4051895acc、redirect_uri=https://oidcproxy.4gaboards.com/callback、scope=openid+profile+email、kc_idp_hint=microsoft
- `依据通用经验`: OAuth 授权取消后应返回原应用登录页

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 使用 Microsoft 登录_正向 | account | - 浏览器可访问 https://demo.4gaboards.com/ - 用户未登录 1. 4ga Boards 实例已启用并配置了 Microsoft SSO 登录。 2. 用户拥有有效的 Microsoft 账号（个人或组织账号）。 3. 用户处于 /login 页面，页面显示 "Continue with Microsoft" 按钮。 | 1. 访问 4ga Boards 实例的 /login 页面。<br>2. 点击 "Continue with Microsoft" 按钮。<br>3. 浏览器跳转至 Microsoft 授权页面（Microsoft 标识平台登录页）。<br>4. 在 Microsoft 页面输入有效的 Microsoft 凭据并登录（如未登录）。<br>5. 确认授权 4ga Boards 访问所需的 Microsoft 账号信息。<br>6. 授权完成后，浏览器跳转回 4ga Boards。<br>1. 用户此前已通过 Microsoft SSO 注册/登录过 4ga Boards。<br>2. 退出登录后，再次访问 /login 页面。<br>3. 点击 "Continue with Microsoft" 按钮。<br>4. 在 Microsoft 端完成授权（如仍保持登录则直接授权）。<br>1. 访问 /login<br>2. 点击 "Continue with Microsoft" 按钮<br>1. 访问 /register<br>2. 点击 "Continue with Microsoft" 按钮 | 1. 成功跳转至 Microsoft OAuth 授权页面。<br>2. 授权成功后，浏览器重定向回 4ga Boards。<br>3. 若该 Microsoft 账号未绑定过 4ga Boards 账号，系统自动创建新账号并登录。<br>4. 若该 Microsoft 账号已绑定，直接登录对应现有账号。<br>5. 最终进入 Dashboard，显示用户项目与看板。<br>1. 直接登录至已存在的 4ga Boards 账号。<br>2. 进入 Dashboard，显示该用户已有的项目和看板数据。<br>3. 未创建重复账号。<br>1. 页面重定向至 Microsoft OAuth2 授权页<br>2. URL 包含 client_id、redirect_uri、scope 等 OAuth 参数<br>3. 页面显示 "Trying to sign you in"<br>1. 页面重定向至 Microsoft OAuth2 授权页<br>2. URL 包含 OAuth 参数<br>3. 页面显示 "Trying to sign you in" | `docs/Getting_Started/account.md#SSO sign-in`: "If you/your organization have enabled SSO sign-in you can register using your Google account (currently, only Google SSO is supported)."<br>`依据通用经验`: 授权取消、权限拒绝、服务不可用是 SSO 登录的典型异常场景。<br>`依据通用经验`: OAuth 授权取消后应返回原应用登录页 |
| 使用 Microsoft 登录_反向 | account | - 浏览器可访问 https://demo.4gaboards.com/ - 用户未登录 1. 4ga Boards 实例已启用并配置了 Microsoft SSO 登录。 2. 用户拥有有效的 Microsoft 账号（个人或组织账号）。 3. 用户处于 /login 页面，页面显示 "Continue with Microsoft" 按钮。 | 1. 访问 /login 页面，点击 "Continue with Microsoft"。<br>2. 浏览器跳转至 Microsoft 授权页面。<br>3. 在 Microsoft 页面点击 "Cancel" 或关闭授权窗口/浏览器返回。<br>1. 访问 /login 页面，点击 "Continue with Microsoft"。<br>2. 在 Microsoft 授权页面拒绝授予 4ga Boards 所需权限。<br>1. 访问 /login 页面，点击 "Continue with Microsoft"。<br>2. Microsoft OAuth 服务暂时不可用或网络中断。<br>1. 在 /login 点击 "Continue with Microsoft"<br>2. 在 Microsoft 授权页点击取消或返回 | 1. 用户返回到 4ga Boards 的 /login 页面。<br>2. 系统未创建新账号，未登录。<br>3. 页面显示通用提示信息（如 "Login cancelled" 或保持静默）。<br>1. 用户返回到 4ga Boards 的 /login 页面。<br>2. 登录失败，系统提示授权被拒绝。<br>3. 未创建账号，未登录。<br>1. 页面跳转失败或超时。<br>2. 4ga Boards 显示错误提示（如 "Microsoft login unavailable, please try again later"）。<br>3. 未登录，用户可重新尝试或选择本地登录。<br>1. 页面返回 4ga Boards 登录页<br>2. 用户未登录 | `docs/Getting_Started/account.md#SSO sign-in`: "If you/your organization have enabled SSO sign-in you can register using your Google account (currently, only Google SSO is supported)."<br>`依据通用经验`: 授权取消、权限拒绝、服务不可用是 SSO 登录的典型异常场景。<br>`依据通用经验`: OAuth 授权取消后应返回原应用登录页 |
