# 本地登录（邮箱/用户名+密码）
by: case_designer, case_prospector
功能点编码: fc-account-local-login

## 关联功能
- 编码: fc-account-local-login
- 模块: 登录与注册
- 依赖前置功能点: 无

## 前置条件
- 浏览器可访问 https://demo.4gaboards.com/
- 用户未登录
1. 用户已注册并拥有有效的邮箱/用户名和密码。
2. 访问 4ga Boards 实例的 /login 页面。
3. 网络连接正常，实例可用。

## 用例列表

### 正常邮箱登录 [正向]
步骤:
1. 打开浏览器，访问 4ga Boards 实例的 /login 页面。
2. 在邮箱/用户名输入框中输入已注册的邮箱地址。
3. 在密码输入框中输入正确的密码。
4. 点击 "Log in" 按钮。

预期:
1. 页面成功跳转到用户 Dashboard。
2. 页面显示用户默认项目 "Getting started" 和看板 "Learn 4ga Boards"。
3. 顶部导航栏显示当前用户头像/用户名。

### 用户名登录 [正向]
步骤:
1. 访问 /login 页面。
2. 在邮箱/用户名输入框中输入已注册的用户名（而非邮箱）。
3. 在密码输入框中输入正确的密码。
4. 点击 "Log in" 按钮。

预期:
1. 页面成功跳转到用户 Dashboard。
2. 系统正确识别用户名并登录对应账号。

### 从注册页跳转后登录 [替代]
步骤:
1. 访问 /register 页面。
2. 点击页面上的登录入口或返回链接（如有）。
3. 跳转到 /login 页面后，输入正确的邮箱和密码。
4. 点击 "Log in" 按钮。

预期:
1. 成功从注册页跳转至登录页。
2. 使用正确的凭据登录后，正常进入 Dashboard。

### 密码长度边界 [边界]
步骤:
1. 访问 /login 页面。
2. 输入已注册邮箱。
3. 输入满足系统要求的最长/最短允许长度的密码。
4. 点击 "Log in" 按钮。

预期:
1. 若密码长度在允许范围内且正确，正常登录成功并进入 Dashboard。
2. 系统对边界长度密码正常处理，无异常报错。

### 邮箱格式错误 [负向]
步骤:
1. 访问 /login 页面。
2. 在邮箱输入框中输入格式无效的字符串（如 "not-an-email"）。
3. 输入任意密码。
4. 点击 "Log in" 按钮。

预期:
1. 登录失败，页面停留在 /login。
2. 系统提示邮箱格式无效或提示 "Invalid email or password"。
3. 未跳转至 Dashboard。

### 密码错误 [负向]
步骤:
1. 访问 /login 页面。
2. 输入已注册的正确邮箱。
3. 输入错误的密码（如大小写错误、少一位）。
4. 点击 "Log in" 按钮。

预期:
1. 登录失败，页面停留在 /login。
2. 系统提示 "Invalid email or password" 或类似错误信息。
3. 未泄露密码是否正确的具体信息（防枚举）。

### 空值提交 [负向]
步骤:
1. 访问 /login 页面。
2. 不填写邮箱/用户名输入框，留空。
3. 不填写密码输入框，留空。
4. 点击 "Log in" 按钮。

预期:
1. 登录失败，页面停留在 /login。
2. 系统提示邮箱/用户名和密码为必填项。
3. 未触发后端登录请求或请求被前端拦截。

### 不存在的账号 [负向]
步骤:
1. 访问 /login 页面。
2. 输入一个未注册过的邮箱地址（如 "nonexistent@example.com"）。
3. 输入任意密码。
4. 点击 "Log in" 按钮。

预期:
1. 登录失败，页面停留在 /login。
2. 系统提示 "Invalid email or password" 或类似通用错误信息。
3. 未明确提示该账号不存在（防用户枚举攻击）。

### 使用有效邮箱和密码登录 [正向]
步骤:
1. 访问 /login
2. 在 "Email or username" 字段输入已注册邮箱
3. 在 "Password" 字段输入对应密码
4. 点击 "Log in" 按钮

预期:
1. 页面跳转至 Dashboard（/）
2. 顶部导航栏显示用户头像/用户名
3. API /api/access-tokens 返回 200 及 JWT token

### 使用有效用户名和密码登录 [正向]
步骤:
1. 访问 /login
2. 在 "Email or username" 字段输入已注册用户名
3. 在 "Password" 字段输入对应密码
4. 点击 "Log in" 按钮

预期:
1. 页面跳转至 Dashboard（/）
2. 顶部导航栏显示用户头像/用户名
3. API /api/access-tokens 返回 200 及 JWT token

### 从受保护页面被重定向后登录 [替代]
步骤:
1. 在未登录状态下直接访问 /
2. 页面自动重定向至 /login
3. 输入有效凭据并点击 "Log in"

预期:
1. 自动跳转回 Dashboard（/）
2. 用户处于已登录状态

### 空字段提交 [边界]
步骤:
1. 访问 /login
2. 保持 "Email or username" 和 "Password" 为空
3. 点击 "Log in" 按钮

预期:
1. 页面未发生跳转
2. 无 API 请求发出
3. 浏览器 HTML5 必填验证阻止提交

### 无效凭据登录 [负向]
步骤:
1. 访问 /login
2. 输入不存在的邮箱或用户名
3. 输入任意密码
4. 点击 "Log in" 按钮

预期:
1. 页面停留在 /login
2. 页面上方显示提示 "Invalid username or password"
3. 提示旁带有可关闭的 "Close" 按钮
4. API /api/access-tokens 返回 401 Unauthorized

### SQL 注入与 XSS 尝试 [负向]
步骤:
1. 访问 /login
2. 在 "Email or username" 字段输入 "<script>alert(1)</script>"
3. 在 "Password" 字段输入任意值
4. 点击 "Log in" 按钮

预期:
1. 页面未发生异常跳转或脚本执行
2. 登录失败并显示 "Invalid username or password"
3. 输入被安全转义处理

## 来源依据
- `docs/Getting_Started/account.md#Installation and creating an account`: "To do this, simply go to the web adress of your 4ga Boards."
- `docs/Getting_Started/account.md#Login screen`: 登录页包含输入邮箱/用户名和密码的输入框及 Log in 按钮。
- `docs/README.md#怎么进去：自己注册一个，别用共享账号`: "密码自己定（要含大小写+数字+符号）"
- `docs/README.md#历史遗留`: "共享账号已经登不进去了（401），别再试。"
- `依据通用经验`: 空值提交、格式错误、密码错误、不存在的账号是登录系统的典型异常场景。
- `依据实测观察`: 登录页 /login 包含 Email or username 与 Password 两个文本框及 Toggle password visibility、Log in 按钮
- `依据实测观察`: 空字段点击 Log in 时无网络请求，推测为 HTML5 验证拦截
- `依据实测观察`: 错误凭据提交后 API 返回 401，页面提示 "Invalid username or password"
- `依据实测观察`: 未登录访问 / 自动重定向至 /login
- `依据通用经验`: SQL 注入与 XSS 属于典型安全边界场景

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 本地登录（邮箱/用户名+密码）_正向 | account | - 浏览器可访问 https://demo.4gaboards.com/ - 用户未登录 1. 用户已注册并拥有有效的邮箱/用户名和密码。 2. 访问 4ga Boards 实例的 /login 页面。 3. 网络连接正常，实例可用。 | 1. 打开浏览器，访问 4ga Boards 实例的 /login 页面。<br>2. 在邮箱/用户名输入框中输入已注册的邮箱地址。<br>3. 在密码输入框中输入正确的密码。<br>4. 点击 "Log in" 按钮。<br>1. 访问 /login 页面。<br>2. 在邮箱/用户名输入框中输入已注册的用户名（而非邮箱）。<br>3. 在密码输入框中输入正确的密码。<br>4. 点击 "Log in" 按钮。<br>1. 访问 /register 页面。<br>2. 点击页面上的登录入口或返回链接（如有）。<br>3. 跳转到 /login 页面后，输入正确的邮箱和密码。<br>4. 点击 "Log in" 按钮。<br>1. 访问 /login<br>2. 在 "Email or username" 字段输入已注册邮箱<br>3. 在 "Password" 字段输入对应密码<br>4. 点击 "Log in" 按钮<br>1. 访问 /login<br>2. 在 "Email or username" 字段输入已注册用户名<br>3. 在 "Password" 字段输入对应密码<br>4. 点击 "Log in" 按钮<br>1. 在未登录状态下直接访问 /<br>2. 页面自动重定向至 /login<br>3. 输入有效凭据并点击 "Log in" | 1. 页面成功跳转到用户 Dashboard。<br>2. 页面显示用户默认项目 "Getting started" 和看板 "Learn 4ga Boards"。<br>3. 顶部导航栏显示当前用户头像/用户名。<br>1. 页面成功跳转到用户 Dashboard。<br>2. 系统正确识别用户名并登录对应账号。<br>1. 成功从注册页跳转至登录页。<br>2. 使用正确的凭据登录后，正常进入 Dashboard。<br>1. 页面跳转至 Dashboard（/）<br>2. 顶部导航栏显示用户头像/用户名<br>3. API /api/access-tokens 返回 200 及 JWT token<br>1. 页面跳转至 Dashboard（/）<br>2. 顶部导航栏显示用户头像/用户名<br>3. API /api/access-tokens 返回 200 及 JWT token<br>1. 自动跳转回 Dashboard（/）<br>2. 用户处于已登录状态 | `docs/Getting_Started/account.md#Installation and creating an account`: "To do this, simply go to the web adress of your 4ga Boards."<br>`docs/Getting_Started/account.md#Login screen`: 登录页包含输入邮箱/用户名和密码的输入框及 Log in 按钮。<br>`docs/README.md#怎么进去：自己注册一个，别用共享账号`: "密码自己定（要含大小写+数字+符号）"<br>`docs/README.md#历史遗留`: "共享账号已经登不进去了（401），别再试。"<br>`依据通用经验`: 空值提交、格式错误、密码错误、不存在的账号是登录系统的典型异常场景。<br>`依据通用经验`: SQL 注入与 XSS 属于典型安全边界场景 |
| 本地登录（邮箱/用户名+密码）_反向 | account | - 浏览器可访问 https://demo.4gaboards.com/ - 用户未登录 1. 用户已注册并拥有有效的邮箱/用户名和密码。 2. 访问 4ga Boards 实例的 /login 页面。 3. 网络连接正常，实例可用。 | 1. 访问 /login 页面。<br>2. 输入已注册邮箱。<br>3. 输入满足系统要求的最长/最短允许长度的密码。<br>4. 点击 "Log in" 按钮。<br>1. 访问 /login 页面。<br>2. 在邮箱输入框中输入格式无效的字符串（如 "not-an-email"）。<br>3. 输入任意密码。<br>4. 点击 "Log in" 按钮。<br>1. 访问 /login 页面。<br>2. 输入已注册的正确邮箱。<br>3. 输入错误的密码（如大小写错误、少一位）。<br>4. 点击 "Log in" 按钮。<br>1. 访问 /login 页面。<br>2. 不填写邮箱/用户名输入框，留空。<br>3. 不填写密码输入框，留空。<br>4. 点击 "Log in" 按钮。<br>1. 访问 /login 页面。<br>2. 输入一个未注册过的邮箱地址（如 "nonexistent@example.com"）。<br>3. 输入任意密码。<br>4. 点击 "Log in" 按钮。<br>1. 访问 /login<br>2. 保持 "Email or username" 和 "Password" 为空<br>3. 点击 "Log in" 按钮<br>1. 访问 /login<br>2. 输入不存在的邮箱或用户名<br>3. 输入任意密码<br>4. 点击 "Log in" 按钮<br>1. 访问 /login<br>2. 在 "Email or username" 字段输入 "＜script＞alert(1)＜/script＞"<br>3. 在 "Password" 字段输入任意值<br>4. 点击 "Log in" 按钮 | 1. 若密码长度在允许范围内且正确，正常登录成功并进入 Dashboard。<br>2. 系统对边界长度密码正常处理，无异常报错。<br>1. 登录失败，页面停留在 /login。<br>2. 系统提示邮箱格式无效或提示 "Invalid email or password"。<br>3. 未跳转至 Dashboard。<br>1. 登录失败，页面停留在 /login。<br>2. 系统提示 "Invalid email or password" 或类似错误信息。<br>3. 未泄露密码是否正确的具体信息（防枚举）。<br>1. 登录失败，页面停留在 /login。<br>2. 系统提示邮箱/用户名和密码为必填项。<br>3. 未触发后端登录请求或请求被前端拦截。<br>1. 登录失败，页面停留在 /login。<br>2. 系统提示 "Invalid email or password" 或类似通用错误信息。<br>3. 未明确提示该账号不存在（防用户枚举攻击）。<br>1. 页面未发生跳转<br>2. 无 API 请求发出<br>3. 浏览器 HTML5 必填验证阻止提交<br>1. 页面停留在 /login<br>2. 页面上方显示提示 "Invalid username or password"<br>3. 提示旁带有可关闭的 "Close" 按钮<br>4. API /api/access-tokens 返回 401 Unauthorized<br>1. 页面未发生异常跳转或脚本执行<br>2. 登录失败并显示 "Invalid username or password"<br>3. 输入被安全转义处理 | `docs/Getting_Started/account.md#Installation and creating an account`: "To do this, simply go to the web adress of your 4ga Boards."<br>`docs/Getting_Started/account.md#Login screen`: 登录页包含输入邮箱/用户名和密码的输入框及 Log in 按钮。<br>`docs/README.md#怎么进去：自己注册一个，别用共享账号`: "密码自己定（要含大小写+数字+符号）"<br>`docs/README.md#历史遗留`: "共享账号已经登不进去了（401），别再试。"<br>`依据通用经验`: 空值提交、格式错误、密码错误、不存在的账号是登录系统的典型异常场景。<br>`依据通用经验`: SQL 注入与 XSS 属于典型安全边界场景 |
