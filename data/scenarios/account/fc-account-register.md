# 注册新账号（邮箱+密码+接受条款）
by: case_designer, case_prospector
功能点编码: fc-account-register

## 关联功能
- 编码: fc-account-register
- 模块: 登录与注册
- 依赖前置功能点: 无

## 前置条件
- 浏览器可访问 https://demo.4gaboards.com/
- 用户未登录
1. 4ga Boards 实例的注册功能处于启用状态（未被管理员禁用）。
2. 用户未登录，可访问 /register 页面。
3. 网络连接正常，实例可用。

## 用例列表

### 正常注册（全字段正确） [正向]
步骤:
1. 打开浏览器，访问 4ga Boards 实例的 /register 页面。
2. 在邮箱输入框中输入一个未被注册过的有效邮箱地址（如 "uc-12345678@example.com"）。
3. 在密码输入框中输入符合复杂度要求的密码（含大小写字母、数字、符号，如 "MyP@ssw0rd!"）。
4. 勾选 "Terms of service" 和 "Privacy Policy" 复选框。
5. 点击 "Register" 按钮。

预期:
1. 注册成功，页面自动跳转至 Dashboard。
2. 系统创建新账号，显示默认项目 "Getting started" 和看板 "Learn 4ga Boards"。
3. 顶部导航栏显示当前用户头像/用户名。
4. 新用户自动获得管理员权限（依据 README 中演示站特性）。

### 从登录页进入注册 [替代]
步骤:
1. 访问 /login 页面。
2. 点击 "Create an account" 按钮。
3. 页面跳转至 /register。
4. 填写正确的邮箱、密码，勾选条款，点击 "Register"。

预期:
1. 成功从登录页跳转至注册页。
2. 使用正确信息注册后，正常进入 Dashboard，账号创建成功。

### 密码刚好满足复杂度要求 [边界]
步骤:
1. 访问 /register 页面。
2. 输入未被使用的有效邮箱。
3. 输入刚好满足系统最小复杂度要求的密码（如符合最低长度且包含必需的字符类型）。
4. 勾选条款，点击 "Register"。

预期:
1. 注册成功，页面跳转至 Dashboard。
2. 系统对该边界长度和复杂度的密码正常处理，无异常报错。

### 邮箱格式边界 [边界]
步骤:
1. 访问 /register 页面。
2. 在邮箱输入框中输入格式处于边界状态的字符串（如包含特殊字符的邮箱、超长邮箱域名）。
3. 输入有效密码，勾选条款，点击 "Register"。

预期:
1. 若邮箱格式有效（符合 RFC 5322 一般规则），注册流程继续。
2. 若邮箱格式明显无效，前端或后端进行校验并提示错误，阻止注册。

### 邮箱已存在 [负向]
步骤:
1. 访问 /register 页面。
2. 输入一个已被其他用户注册过的邮箱地址。
3. 输入符合要求的密码，勾选条款，点击 "Register"。

预期:
1. 注册失败，页面停留在 /register。
2. 系统提示 "Email already in use" 或类似信息。
3. 未创建重复账号，未覆盖已有账号数据。

### 密码复杂度不足 [负向]
步骤:
1. 访问 /register 页面。
2. 输入未被使用的有效邮箱。
3. 输入不符合复杂度要求的密码（如纯数字 "123456"、纯小写 "password"、无符号 "Pass1234"）。
4. 勾选条款，点击 "Register"。

预期:
1. 注册失败，页面停留在 /register。
2. 系统提示密码复杂度不足，明确说明要求（如需包含大小写+数字+符号）。
3. 未创建账号。

### 未接受条款 [负向]
步骤:
1. 访问 /register 页面。
2. 输入未被使用的有效邮箱。
3. 输入符合要求的密码。
4. 不勾选 "Terms of service" 和/或 "Privacy Policy" 复选框。
5. 点击 "Register" 按钮。

预期:
1. 注册失败，页面停留在 /register。
2. 系统提示必须接受条款才能继续注册。
3. Register 按钮可能处于禁用状态，或点击后触发校验提示。

### 空值提交 [负向]
步骤:
1. 访问 /register 页面。
2. 不填写邮箱输入框，留空。
3. 不填写密码输入框，留空。
4. 不勾选条款复选框。
5. 点击 "Register" 按钮。

预期:
1. 注册失败，页面停留在 /register。
2. 系统提示邮箱、密码、条款为必填项。
3. 未触发后端注册请求或请求被前端拦截。

### 邮箱格式无效 [负向]
步骤:
1. 访问 /register 页面。
2. 在邮箱输入框中输入明显无效的格式（如 "not-an-email"、"@example.com"、"user@"）。
3. 输入有效密码，勾选条款，点击 "Register"。

预期:
1. 注册失败，页面停留在 /register。
2. 系统提示邮箱格式无效。
3. 未创建账号。

### 使用有效邮箱、密码并同意条款注册 [正向]
步骤:
1. 访问 /register
2. 在 Email 字段输入未使用的有效邮箱
3. 在 Password 字段输入符合要求的密码
4. 勾选 "Accept" 复选框同意 Terms of Service 和 Privacy Policy
5. 点击 "Register" 按钮

预期:
1. 页面跳转至 Dashboard（/）
2. 用户自动登录
3. API /api/register 返回 200 及 JWT token

### 从登录页入口进入注册 [替代]
步骤:
1. 访问 /login
2. 点击 "Create an account" 按钮
3. 页面跳转至 /register
4. 完成注册流程

预期:
1. 成功跳转至注册页
2. 注册成功后自动登录并进入 Dashboard

### 空字段提交 [边界]
步骤:
1. 访问 /register
2. 保持所有字段为空
3. 点击 "Register" 按钮

预期:
1. 页面未发生跳转
2. 无 API 请求发出
3. 浏览器 HTML5 必填验证阻止提交

### 未勾选同意条款 [边界]
步骤:
1. 访问 /register
2. 输入有效邮箱和密码
3. 不勾选 "Accept" 复选框
4. 点击 "Register" 按钮

预期:
1. 页面未跳转至 Dashboard
2. 显示提示 "Please accept Terms of Service and Privacy Policy"
3. API /api/register 返回 409 Conflict
4. 响应体包含 "code":"E_CONFLICT","message":"Policy not accepted"

### 使用已存在的邮箱注册 [负向]
步骤:
1. 访问 /register
2. 输入已注册过的邮箱地址
3. 输入有效密码并勾选同意条款
4. 点击 "Register" 按钮

预期:
1. 页面未跳转
2. 显示提示 "Email already in use"
3. API /api/register 返回 409 Conflict
4. 响应体包含 "code":"E_CONFLICT","message":"Email already in use"

### 无效邮箱格式注册 [负向]
步骤:
1. 访问 /register
2. 输入无效邮箱格式（如 "invalid-email"）
3. 输入有效密码并勾选同意条款
4. 点击 "Register" 按钮

预期:
1. 页面未跳转
2. 浏览器 HTML5 邮箱格式验证阻止提交或 API 返回格式错误

### XSS 注入尝试注册 [负向]
步骤:
1. 访问 /register
2. 在 Email 字段输入 "<script>alert(1)</script>"
3. 输入密码并勾选同意条款
4. 点击 "Register" 按钮

预期:
1. 注册失败
2. 无脚本执行
3. 输入被安全处理

## 来源依据
- `docs/Getting_Started/account.md#Installation and creating an account`: "If you don't have an account yet, you can register by clicking "Create an account" button. Remember to choose a strong password and accept the "Terms of service" and Privacy Policy"."
- `docs/README.md#怎么进去：自己注册一个，别用共享账号`: "邮箱编一个没人用过的：`uc-<8位随机>@example.com`；密码自己定（要含大小写+数字+符号）；勾上 Terms 那个复选框，再点 Register；看到「Email already in use」= 换一个邮箱。"
- `docs/README.md#演示实例的已知限制`: "每个新用户都拿到管理员权限"
- `依据通用经验`: 空值提交、格式错误、密码复杂度不足、邮箱已存在是注册系统的典型异常场景。
- `依据实测观察`: 注册页包含 Email、Password、Accept 复选框及 Register 按钮
- `依据实测观察`: 未勾选 Accept 时 API 返回 409，提示 "Policy not accepted"
- `依据实测观察`: 已存在邮箱注册时 API 返回 409，提示 "Email already in use"
- `依据实测观察`: 注册成功后自动跳转至 Dashboard 并返回 JWT token
- `依据通用经验`: XSS 注入属于典型安全边界场景

## 测试执行结果（2026-09-11）

| 场景 | 结果 | 证据截图 |
|---|---|---|
| 正常注册（全字段正确） [正向] | 过 | ![](../sessions/session_20260911_062341_m6ss/account/fc-account-register/dashboard_pass.png) |
| 从登录页进入注册 [替代] | 过 | ![](../sessions/session_20260911_062341_m6ss/account/fc-account-register/scenario_login_to_register_pass.png) |
| 密码刚好满足复杂度要求 [边界] | 不过 | ![](../sessions/session_20260911_062341_m6ss/account/fc-account-register/scenario3_weak_password.png) |
| 邮箱格式边界 [边界] | 过 | ![](../sessions/session_20260911_062341_m6ss/account/fc-account-register/scenario4_boundary_email_pass.png) |
| 邮箱已存在 [负向] | 过 | ![](../sessions/session_20260911_062341_m6ss/account/fc-account-register/scenario5_email_exists_neg.png) |
| 密码复杂度不足 [负向] | 过 | ![](../sessions/session_20260911_062341_m6ss/account/fc-account-register/scenario6_weak_password_neg.png) |
| 未接受条款 [负向] | 过 | ![](../sessions/session_20260911_062341_m6ss/account/fc-account-register/scenario7_no_accept.png) |
| 空值提交 [负向] | 过 | ![](../sessions/session_20260911_062341_m6ss/account/fc-account-register/scenario8_empty_submit.png) |
| 邮箱格式无效 [负向] | 过 | ![](../sessions/session_20260911_062341_m6ss/account/fc-account-register/scenario9_invalid_email.png) |
| 使用有效邮箱、密码并同意条款注册 [正向] | 过 | ![](../sessions/session_20260911_062341_m6ss/account/fc-account-register/dashboard_pass.png) |
| 从登录页入口进入注册 [替代] | 过 | ![](../sessions/session_20260911_062341_m6ss/account/fc-account-register/scenario_login_to_register_pass.png) |
| 空字段提交 [边界] | 过 | ![](../sessions/session_20260911_062341_m6ss/account/fc-account-register/scenario8_empty_submit.png) |
| 未勾选同意条款 [边界] | 过 | ![](../sessions/session_20260911_062341_m6ss/account/fc-account-register/scenario7_no_accept.png) |
| 使用已存在的邮箱注册 [负向] | 过 | ![](../sessions/session_20260911_062341_m6ss/account/fc-account-register/scenario5_email_exists_neg.png) |
| 无效邮箱格式注册 [负向] | 过 | ![](../sessions/session_20260911_062341_m6ss/account/fc-account-register/scenario9_invalid_email.png) |
| XSS 注入尝试注册 [负向] | 过 | ![](../sessions/session_20260911_062341_m6ss/account/fc-account-register/scenario16_xss.png) |

**测试执行员**: tester (session_20260911_062341_m6ss)
**执行日期**: 2026-09-11

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 注册新账号（邮箱+密码+接受条款）_正向 | account | - 浏览器可访问 https://demo.4gaboards.com/ - 用户未登录 1. 4ga Boards 实例的注册功能处于启用状态（未被管理员禁用）。 2. 用户未登录，可访问 /register 页面。 3. 网络连接正常，实例可用。 | 1. 打开浏览器，访问 4ga Boards 实例的 /register 页面。<br>2. 在邮箱输入框中输入一个未被注册过的有效邮箱地址（如 "uc-12345678@example.com"）。<br>3. 在密码输入框中输入符合复杂度要求的密码（含大小写字母、数字、符号，如 "MyP@ssw0rd!"）。<br>4. 勾选 "Terms of service" 和 "Privacy Policy" 复选框。<br>5. 点击 "Register" 按钮。<br>1. 访问 /login 页面。<br>2. 点击 "Create an account" 按钮。<br>3. 页面跳转至 /register。<br>4. 填写正确的邮箱、密码，勾选条款，点击 "Register"。<br>1. 访问 /register<br>2. 在 Email 字段输入未使用的有效邮箱<br>3. 在 Password 字段输入符合要求的密码<br>4. 勾选 "Accept" 复选框同意 Terms of Service 和 Privacy Policy<br>5. 点击 "Register" 按钮<br>1. 访问 /login<br>2. 点击 "Create an account" 按钮<br>3. 页面跳转至 /register<br>4. 完成注册流程 | 1. 注册成功，页面自动跳转至 Dashboard。<br>2. 系统创建新账号，显示默认项目 "Getting started" 和看板 "Learn 4ga Boards"。<br>3. 顶部导航栏显示当前用户头像/用户名。<br>4. 新用户自动获得管理员权限（依据 README 中演示站特性）。<br>1. 成功从登录页跳转至注册页。<br>2. 使用正确信息注册后，正常进入 Dashboard，账号创建成功。<br>1. 页面跳转至 Dashboard（/）<br>2. 用户自动登录<br>3. API /api/register 返回 200 及 JWT token<br>1. 成功跳转至注册页<br>2. 注册成功后自动登录并进入 Dashboard | `docs/Getting_Started/account.md#Installation and creating an account`: "If you don't have an account yet, you can register by clicking "Create an account" button. Remember to choose a strong password and accept the "Terms of service" and Privacy Policy"."<br>`docs/README.md#怎么进去：自己注册一个，别用共享账号`: "邮箱编一个没人用过的：`uc-＜8位随机＞@example.com`；密码自己定（要含大小写+数字+符号）；勾上 Terms 那个复选框，再点 Register；看到「Email already in use」= 换一个邮箱。"<br>`docs/README.md#演示实例的已知限制`: "每个新用户都拿到管理员权限"<br>`依据通用经验`: 空值提交、格式错误、密码复杂度不足、邮箱已存在是注册系统的典型异常场景。<br>`依据通用经验`: XSS 注入属于典型安全边界场景 |
| 注册新账号（邮箱+密码+接受条款）_反向 | account | - 浏览器可访问 https://demo.4gaboards.com/ - 用户未登录 1. 4ga Boards 实例的注册功能处于启用状态（未被管理员禁用）。 2. 用户未登录，可访问 /register 页面。 3. 网络连接正常，实例可用。 | 1. 访问 /register 页面。<br>2. 输入未被使用的有效邮箱。<br>3. 输入刚好满足系统最小复杂度要求的密码（如符合最低长度且包含必需的字符类型）。<br>4. 勾选条款，点击 "Register"。<br>1. 访问 /register 页面。<br>2. 在邮箱输入框中输入格式处于边界状态的字符串（如包含特殊字符的邮箱、超长邮箱域名）。<br>3. 输入有效密码，勾选条款，点击 "Register"。<br>1. 访问 /register 页面。<br>2. 输入一个已被其他用户注册过的邮箱地址。<br>3. 输入符合要求的密码，勾选条款，点击 "Register"。<br>1. 访问 /register 页面。<br>2. 输入未被使用的有效邮箱。<br>3. 输入不符合复杂度要求的密码（如纯数字 "123456"、纯小写 "password"、无符号 "Pass1234"）。<br>4. 勾选条款，点击 "Register"。<br>1. 访问 /register 页面。<br>2. 输入未被使用的有效邮箱。<br>3. 输入符合要求的密码。<br>4. 不勾选 "Terms of service" 和/或 "Privacy Policy" 复选框。<br>5. 点击 "Register" 按钮。<br>1. 访问 /register 页面。<br>2. 不填写邮箱输入框，留空。<br>3. 不填写密码输入框，留空。<br>4. 不勾选条款复选框。<br>5. 点击 "Register" 按钮。<br>1. 访问 /register 页面。<br>2. 在邮箱输入框中输入明显无效的格式（如 "not-an-email"、"@example.com"、"user@"）。<br>3. 输入有效密码，勾选条款，点击 "Register"。<br>1. 访问 /register<br>2. 保持所有字段为空<br>3. 点击 "Register" 按钮<br>1. 访问 /register<br>2. 输入有效邮箱和密码<br>3. 不勾选 "Accept" 复选框<br>4. 点击 "Register" 按钮<br>1. 访问 /register<br>2. 输入已注册过的邮箱地址<br>3. 输入有效密码并勾选同意条款<br>4. 点击 "Register" 按钮<br>1. 访问 /register<br>2. 输入无效邮箱格式（如 "invalid-email"）<br>3. 输入有效密码并勾选同意条款<br>4. 点击 "Register" 按钮<br>1. 访问 /register<br>2. 在 Email 字段输入 "＜script＞alert(1)＜/script＞"<br>3. 输入密码并勾选同意条款<br>4. 点击 "Register" 按钮 | 1. 注册成功，页面跳转至 Dashboard。<br>2. 系统对该边界长度和复杂度的密码正常处理，无异常报错。<br>1. 若邮箱格式有效（符合 RFC 5322 一般规则），注册流程继续。<br>2. 若邮箱格式明显无效，前端或后端进行校验并提示错误，阻止注册。<br>1. 注册失败，页面停留在 /register。<br>2. 系统提示 "Email already in use" 或类似信息。<br>3. 未创建重复账号，未覆盖已有账号数据。<br>1. 注册失败，页面停留在 /register。<br>2. 系统提示密码复杂度不足，明确说明要求（如需包含大小写+数字+符号）。<br>3. 未创建账号。<br>1. 注册失败，页面停留在 /register。<br>2. 系统提示必须接受条款才能继续注册。<br>3. Register 按钮可能处于禁用状态，或点击后触发校验提示。<br>1. 注册失败，页面停留在 /register。<br>2. 系统提示邮箱、密码、条款为必填项。<br>3. 未触发后端注册请求或请求被前端拦截。<br>1. 注册失败，页面停留在 /register。<br>2. 系统提示邮箱格式无效。<br>3. 未创建账号。<br>1. 页面未发生跳转<br>2. 无 API 请求发出<br>3. 浏览器 HTML5 必填验证阻止提交<br>1. 页面未跳转至 Dashboard<br>2. 显示提示 "Please accept Terms of Service and Privacy Policy"<br>3. API /api/register 返回 409 Conflict<br>4. 响应体包含 "code":"E_CONFLICT","message":"Policy not accepted"<br>1. 页面未跳转<br>2. 显示提示 "Email already in use"<br>3. API /api/register 返回 409 Conflict<br>4. 响应体包含 "code":"E_CONFLICT","message":"Email already in use"<br>1. 页面未跳转<br>2. 浏览器 HTML5 邮箱格式验证阻止提交或 API 返回格式错误<br>1. 注册失败<br>2. 无脚本执行<br>3. 输入被安全处理 | `docs/Getting_Started/account.md#Installation and creating an account`: "If you don't have an account yet, you can register by clicking "Create an account" button. Remember to choose a strong password and accept the "Terms of service" and Privacy Policy"."<br>`docs/README.md#怎么进去：自己注册一个，别用共享账号`: "邮箱编一个没人用过的：`uc-＜8位随机＞@example.com`；密码自己定（要含大小写+数字+符号）；勾上 Terms 那个复选框，再点 Register；看到「Email already in use」= 换一个邮箱。"<br>`docs/README.md#演示实例的已知限制`: "每个新用户都拿到管理员权限"<br>`依据通用经验`: 空值提交、格式错误、密码复杂度不足、邮箱已存在是注册系统的典型异常场景。<br>`依据通用经验`: XSS 注入属于典型安全边界场景 |
