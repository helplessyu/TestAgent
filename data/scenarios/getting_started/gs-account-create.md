# 注册新账号（邮箱+密码）
by: case_designer, case_prospector
功能点编码: gs-account-create

## 关联功能
- 编码: gs-account-create
- 模块: Getting Started
- 依赖前置功能点: fc-account-register

## 前置条件
- 实例管理员未禁用本地注册（localRegistrationEnabled=true）
- 未登录状态，可访问 demo.4gaboards.com
用户未注册账号；访问 4ga Boards 实例登录页；实例管理员未禁用注册功能。

## 用例列表

### 通过注册页面完整注册新账号 [正向]
步骤:
1. 访问实例登录页 /login
2. 点击 "Create an account" 按钮
3. 在注册页输入未注册过的有效邮箱地址
4. 输入符合强度要求的密码
5. 勾选接受 "Terms of service" 和 "Privacy Policy"
6. 点击 "Register" 按钮提交

预期:
1. 页面跳转至注册表单页
2. 邮箱、密码、条款接受状态已填入
3. 系统验证输入有效性
4. 账号创建成功
5. 页面重定向至应用首页或显示注册成功提示需验证邮箱

### 从登录页入口进入注册流程 [替代]
步骤:
1. 访问实例登录页面 /login
2. 点击 "Create an account" 按钮

预期:
1. 页面从登录页跳转至注册页，显示邮箱、密码、条款等输入字段

### 密码强度临界值验证 [边界]
步骤:
1. 进入注册页
2. 输入长度刚好达到最小要求或不含必要字符类型的密码
3. 尝试提交

预期:
1. 系统提示密码强度不足或不符合要求，阻止提交
2. 页面停留在注册表单，已填信息保留

### 使用已注册邮箱重复注册 [负向]
步骤:
1. 在注册页输入系统中已存在的邮箱地址
2. 输入密码并接受条款
3. 点击 Register 提交

预期:
1. 系统提示该邮箱已被注册
2. 注册操作被拒绝，未创建重复账号

### 未接受服务条款 [负向]
步骤:
1. 在注册页输入有效邮箱和密码
2. 不勾选 "Terms of service" 或 "Privacy Policy"
3. 尝试点击 Register

预期:
1. Register 按钮置灰不可点击，或点击后系统提示必须接受条款
2. 注册未执行

### 管理员已禁用注册功能 [负向]
步骤:
1. 访问登录页 /login

预期:
1. 页面不显示 "Create an account" 按钮
2. 或页面显示注册功能已被管理员禁用

### 必填字段为空 [负向]
步骤:
1. 访问注册页
2. 不填写任何字段，直接点击 Register

预期:
1. 表单验证失败，提示邮箱和密码为必填字段
2. 注册未执行

### 邮箱格式无效 [负向]
步骤:
1. 在注册页邮箱字段输入不符合邮箱格式的字符串（如 "test@"）
2. 点击 Register

预期:
1. 系统提示邮箱格式不正确
2. 注册未执行

### 使用有效邮箱和密码注册成功 [正向]
步骤:
1. 访问 https://demo.4gaboards.com/，页面自动重定向至登录页
2. 点击 "Create an account" 按钮，进入注册页
3. 在 Email 输入框填入未注册过的有效邮箱地址
4. 在 Password 输入框填入符合强度要求的密码
5. 勾选 "Accept Terms of Service and Privacy Policy" 复选框
6. 点击 "Register" 按钮提交

预期:
1. 页面跳转至 Dashboard（https://demo.4gaboards.com/）
2. 用户自动登录，右上角显示用户名首字母头像
3. Dashboard 侧边栏自动出现 "Getting started" Project 及其下的 "Learn 4ga Boards" Board
4. 服务端返回 JWT token，响应码 200

### 注册时切换密码可见性 [正向]
步骤:
1. 在注册页 Password 输入框输入密码
2. 点击密码框右侧的 "Toggle password visibility" 按钮
3. 再次点击同一按钮

预期:
1. 第一次点击后，密码以明文形式显示在输入框中
2. 第二次点击后，密码恢复为密文（圆点/星号）显示
3. 输入框旁的密码强度指示条（ProgressBar）随密码长度/复杂度实时变化颜色与宽度

### 空表单点击注册 [边界]
步骤:
1. 进入注册页，不填写 Email 和 Password，不勾选条款
2. 直接点击 "Register" 按钮

预期:
1. 页面不发生跳转，表单不提交
2. Email 输入框获得错误样式（Input_inputError），提示需填写
3. 网络层未观察到 /api/register 请求

### 使用已存在邮箱重复注册 [负向]
步骤:
1. 进入注册页
2. 填入此前已成功注册的邮箱地址
3. 填入密码并勾选条款
4. 点击 "Register" 按钮

预期:
1. 页面停留在注册页，不跳转
2. 页面顶部弹出错误提示："Email already in use"
3. 服务端返回 HTTP 409 Conflict，响应体包含 {"code":"E_CONFLICT","message":"Email already in use"}

### 使用无效邮箱格式注册 [边界]
步骤:
1. 进入注册页
2. 在 Email 输入框填入 "invalid-email"（不含 @ 符号）
3. 填入密码并勾选条款
4. 点击 "Register" 按钮

预期:
1. 页面不发生跳转，表单不提交
2. Email 输入框获得错误样式（Input_inputError）
3. 网络层未观察到 /api/register 请求

### 使用极短密码注册 [边界]
步骤:
1. 进入注册页
2. 填入有效邮箱
3. 在 Password 输入框填入 "short"
4. 勾选条款后点击 "Register"

预期:
1. 页面不发生跳转或提示密码强度不足
2. 密码强度指示条显示为红色（ProgressBar_red），宽度接近 0%
3. 表单提交被阻止或服务端返回密码不符合要求提示

## 来源依据
- `docs/Getting_Started/account.md#Installation and creating an account`: "If you don't have an account yet, you can register by clicking "Create an account" button. Remember to choose a strong password and accept the "Terms of service" and Privacy Policy"."
- `docs/Getting_Started/account.md#Installation and creating an account`: "If you cannot register with both methods, it means the administrator of your instance disabled the registration. Ask your administrator to add you manually."
- `依据通用经验`: 必填字段验证、邮箱格式验证、重复注册保护属于通用注册功能异常处理
- `docs/Getting_Started/account.md#Installation and creating an account`: "If you don't have an account yet, you can register by clicking \"Create an account\" button. Remember to choose a strong password and accept the \"Terms of service\" and Privacy Policy\"."
- `docs/Getting_Started/account.md#Installation and creating an account`: "If you/your organization have enabled SSO sign-in you can register using your Google account (currently, only Google SSO is supported)."
- `依据实测观察`: 注册成功后系统自动创建 "Getting started" Project 与 "Learn 4ga Boards" Board，用户自动登录并跳转至 Dashboard
- `依据通用经验`: 空值、格式错误、重复注册为典型异常场景

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 注册新账号（邮箱+密码）_正向 | getting_started | - 实例管理员未禁用本地注册（localRegistrationEnabled=true） - 未登录状态，可访问 demo.4gaboards.com 用户未注册账号；访问 4ga Boards 实例登录页；实例管理员未禁用注册功能。 | 1. 访问实例登录页 /login<br>2. 点击 "Create an account" 按钮<br>3. 在注册页输入未注册过的有效邮箱地址<br>4. 输入符合强度要求的密码<br>5. 勾选接受 "Terms of service" 和 "Privacy Policy"<br>6. 点击 "Register" 按钮提交<br>1. 访问实例登录页面 /login<br>2. 点击 "Create an account" 按钮<br>1. 访问 https://demo.4gaboards.com/，页面自动重定向至登录页<br>2. 点击 "Create an account" 按钮，进入注册页<br>3. 在 Email 输入框填入未注册过的有效邮箱地址<br>4. 在 Password 输入框填入符合强度要求的密码<br>5. 勾选 "Accept Terms of Service and Privacy Policy" 复选框<br>6. 点击 "Register" 按钮提交<br>1. 在注册页 Password 输入框输入密码<br>2. 点击密码框右侧的 "Toggle password visibility" 按钮<br>3. 再次点击同一按钮 | 1. 页面跳转至注册表单页<br>2. 邮箱、密码、条款接受状态已填入<br>3. 系统验证输入有效性<br>4. 账号创建成功<br>5. 页面重定向至应用首页或显示注册成功提示需验证邮箱<br>1. 页面从登录页跳转至注册页，显示邮箱、密码、条款等输入字段<br>1. 页面跳转至 Dashboard（https://demo.4gaboards.com/）<br>2. 用户自动登录，右上角显示用户名首字母头像<br>3. Dashboard 侧边栏自动出现 "Getting started" Project 及其下的 "Learn 4ga Boards" Board<br>4. 服务端返回 JWT token，响应码 200<br>1. 第一次点击后，密码以明文形式显示在输入框中<br>2. 第二次点击后，密码恢复为密文（圆点/星号）显示<br>3. 输入框旁的密码强度指示条（ProgressBar）随密码长度/复杂度实时变化颜色与宽度 | `docs/Getting_Started/account.md#Installation and creating an account`: "If you don't have an account yet, you can register by clicking "Create an account" button. Remember to choose a strong password and accept the "Terms of service" and Privacy Policy"."<br>`docs/Getting_Started/account.md#Installation and creating an account`: "If you cannot register with both methods, it means the administrator of your instance disabled the registration. Ask your administrator to add you manually."<br>`docs/Getting_Started/account.md#Installation and creating an account`: "If you don't have an account yet, you can register by clicking \"Create an account\" button. Remember to choose a strong password and accept the \"Terms of service\" and Privacy Policy\"."<br>`docs/Getting_Started/account.md#Installation and creating an account`: "If you/your organization have enabled SSO sign-in you can register using your Google account (currently, only Google SSO is supported)."<br>`依据通用经验`: 必填字段验证、邮箱格式验证、重复注册保护属于通用注册功能异常处理<br>`依据通用经验`: 空值、格式错误、重复注册为典型异常场景 |
| 注册新账号（邮箱+密码）_反向 | getting_started | - 实例管理员未禁用本地注册（localRegistrationEnabled=true） - 未登录状态，可访问 demo.4gaboards.com 用户未注册账号；访问 4ga Boards 实例登录页；实例管理员未禁用注册功能。 | 1. 进入注册页<br>2. 输入长度刚好达到最小要求或不含必要字符类型的密码<br>3. 尝试提交<br>1. 在注册页输入系统中已存在的邮箱地址<br>2. 输入密码并接受条款<br>3. 点击 Register 提交<br>1. 在注册页输入有效邮箱和密码<br>2. 不勾选 "Terms of service" 或 "Privacy Policy"<br>3. 尝试点击 Register<br>1. 访问登录页 /login<br>1. 访问注册页<br>2. 不填写任何字段，直接点击 Register<br>1. 在注册页邮箱字段输入不符合邮箱格式的字符串（如 "test@"）<br>2. 点击 Register<br>1. 进入注册页，不填写 Email 和 Password，不勾选条款<br>2. 直接点击 "Register" 按钮<br>1. 进入注册页<br>2. 填入此前已成功注册的邮箱地址<br>3. 填入密码并勾选条款<br>4. 点击 "Register" 按钮<br>1. 进入注册页<br>2. 在 Email 输入框填入 "invalid-email"（不含 @ 符号）<br>3. 填入密码并勾选条款<br>4. 点击 "Register" 按钮<br>1. 进入注册页<br>2. 填入有效邮箱<br>3. 在 Password 输入框填入 "short"<br>4. 勾选条款后点击 "Register" | 1. 系统提示密码强度不足或不符合要求，阻止提交<br>2. 页面停留在注册表单，已填信息保留<br>1. 系统提示该邮箱已被注册<br>2. 注册操作被拒绝，未创建重复账号<br>1. Register 按钮置灰不可点击，或点击后系统提示必须接受条款<br>2. 注册未执行<br>1. 页面不显示 "Create an account" 按钮<br>2. 或页面显示注册功能已被管理员禁用<br>1. 表单验证失败，提示邮箱和密码为必填字段<br>2. 注册未执行<br>1. 系统提示邮箱格式不正确<br>2. 注册未执行<br>1. 页面不发生跳转，表单不提交<br>2. Email 输入框获得错误样式（Input_inputError），提示需填写<br>3. 网络层未观察到 /api/register 请求<br>1. 页面停留在注册页，不跳转<br>2. 页面顶部弹出错误提示："Email already in use"<br>3. 服务端返回 HTTP 409 Conflict，响应体包含 {"code":"E_CONFLICT","message":"Email already in use"}<br>1. 页面不发生跳转，表单不提交<br>2. Email 输入框获得错误样式（Input_inputError）<br>3. 网络层未观察到 /api/register 请求<br>1. 页面不发生跳转或提示密码强度不足<br>2. 密码强度指示条显示为红色（ProgressBar_red），宽度接近 0%<br>3. 表单提交被阻止或服务端返回密码不符合要求提示 | `docs/Getting_Started/account.md#Installation and creating an account`: "If you don't have an account yet, you can register by clicking "Create an account" button. Remember to choose a strong password and accept the "Terms of service" and Privacy Policy"."<br>`docs/Getting_Started/account.md#Installation and creating an account`: "If you cannot register with both methods, it means the administrator of your instance disabled the registration. Ask your administrator to add you manually."<br>`docs/Getting_Started/account.md#Installation and creating an account`: "If you don't have an account yet, you can register by clicking \"Create an account\" button. Remember to choose a strong password and accept the \"Terms of service\" and Privacy Policy\"."<br>`docs/Getting_Started/account.md#Installation and creating an account`: "If you/your organization have enabled SSO sign-in you can register using your Google account (currently, only Google SSO is supported)."<br>`依据通用经验`: 必填字段验证、邮箱格式验证、重复注册保护属于通用注册功能异常处理<br>`依据通用经验`: 空值、格式错误、重复注册为典型异常场景 |
