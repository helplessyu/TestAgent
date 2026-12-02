# 使用测试账号登录
by: case_designer, case_prospector
功能点编码: readme-test-login

## 关联功能
- 编码: readme-test-login
- 模块: README
- 依赖前置功能点: fc-account-local-login

## 前置条件
- 注册场景：使用未曾注册过的邮箱。
- 浏览器可访问 https://demo.4gaboards.com/，网络畅通。
- 登录场景：拥有已注册成功的账号（邮箱格式如 uc-<随机>@example.com，密码含大小写+数字+符号）。
演示实例可正常访问，且已注册有效账号（文档推荐自行注册，共享测试账号已失效）

## 用例列表

### 使用有效凭据登录 [正向]
步骤:
1. 打开浏览器并访问 "https://demo.4gaboards.com/login"
2. 在邮箱输入框输入已注册的有效邮箱地址
3. 在密码输入框输入对应的正确密码
4. 点击 "Log in" 按钮

预期:
1. 成功跳转到 Dashboard 页面
2. 页面显示默认项目 "Getting started" 和看板 "Learn 4ga Boards"

### 从注册页面跳转登录 [替代]
步骤:
1. 打开浏览器并访问 "https://demo.4gaboards.com/register"
2. 点击页面上的 "Already have an account? Log in" 链接
3. 输入有效邮箱和密码
4. 点击 "Log in" 按钮

预期:
1. 成功跳转到登录页面
2. 输入凭据后成功登录并进入 Dashboard

### 勾选 Remember me 后登录 [替代]
步骤:
1. 打开登录页面
2. 输入有效邮箱和密码
3. 勾选 "Remember me" 复选框
4. 点击 "Log in" 按钮

预期:
1. 成功登录进入 Dashboard
2. 在 cookie 有效期内再次访问时自动保持登录状态

### 邮箱格式含特殊字符登录 [边界]
步骤:
1. 打开登录页面
2. 输入包含 "+" 号的邮箱（如 "user+tag@example.com"）
3. 输入对应密码
4. 点击 "Log in" 按钮

预期:
1. 系统正常解析该邮箱格式并尝试验证凭据

### 密码长度边界值登录 [边界]
步骤:
1. 打开登录页面
2. 输入有效邮箱
3. 输入最小允许长度（如 8 位）或最大允许长度的密码
4. 点击 "Log in" 按钮

预期:
1. 系统正常接收密码并尝试验证凭据

### 使用已失效的共享测试账号登录 [负向]
步骤:
1. 打开登录页面
2. 在邮箱输入框输入 "test123@123.com"
3. 在密码输入框输入 "cywtad-gIdquh-4sesfy"
4. 点击 "Log in" 按钮

预期:
1. 登录失败并返回 401 未授权错误
2. 页面提示邮箱或密码无效

### 使用错误密码登录 [负向]
步骤:
1. 打开登录页面
2. 输入有效的注册邮箱
3. 输入与邮箱不匹配的错误密码
4. 点击 "Log in" 按钮

预期:
1. 登录失败
2. 提示 "Invalid email or password" 或同类错误信息，不暴露具体是哪项错误

### 使用未注册邮箱登录 [负向]
步骤:
1. 打开登录页面
2. 输入系统中不存在的邮箱地址
3. 输入任意密码
4. 点击 "Log in" 按钮

预期:
1. 登录失败
2. 提示邮箱或密码错误，不泄露该邮箱是否已注册

### 邮箱字段为空 [负向]
步骤:
1. 打开登录页面
2. 将邮箱输入框留空
3. 在密码输入框输入任意值
4. 点击 "Log in" 按钮

预期:
1. 登录按钮置灰不可点击，或提交后提示 "Email is required"

### 密码字段为空 [负向]
步骤:
1. 打开登录页面
2. 在邮箱输入框输入有效邮箱
3. 将密码输入框留空
4. 点击 "Log in" 按钮

预期:
1. 登录按钮置灰不可点击，或提交后提示 "Password is required"

### 多次连续错误登录 [负向]
步骤:
1. 打开登录页面
2. 输入有效邮箱
3. 连续输入错误密码并点击登录（重复 5-10 次）
4. 最后一次输入正确密码并点击登录

预期:
1. 在多次失败后账号被临时锁定或触发验证码
2. 提示 "Too many failed attempts, please try again later" 或同类信息

### 使用新注册账号成功登录 [正向]
步骤:
1. 打开 https://demo.4gaboards.com/login。
2. 在「Email or username」输入框填入已注册邮箱。
3. 在「Password」输入框填入对应密码。
4. 点击「Log in」按钮。

预期:
1. 页面跳转至 https://demo.4gaboards.com/（Dashboard）。
2. Dashboard 展示默认项目「Getting started」及看板「Learn 4ga Boards」。
3. 顶部导航栏展示用户简称及设置入口，网络请求返回 200 与有效 JWT token。

### 从注册页返回登录页完成登录 [替代]
步骤:
1. 打开 https://demo.4gaboards.com/register。
2. 点击「Back to login page」按钮。
3. 在登录页输入有效邮箱和密码并点击「Log in」。

预期:
1. 页面从 /register 返回 /login。
2. 成功登录后进入 Dashboard。

### 通过 Google SSO 发起登录流程 [替代]
步骤:
1. 打开 https://demo.4gaboards.com/login。
2. 点击「Continue with Google」按钮。

预期:
1. 浏览器跳转至 Google OAuth 授权页（accounts.google.com）。
2. 页面标题包含 "Sign in"，展示 4ga Boards 应用名称及下一步操作指引。

### 通过 Microsoft SSO 发起登录流程 [替代]
步骤:
1. 打开 https://demo.4gaboards.com/login。
2. 点击「Continue with Microsoft」按钮。

预期:
1. 浏览器跳转至 Microsoft 身份提供者授权页。
2. URL 包含 login.microsoftonline.com 或对应 OIDC 代理。

### 通过 GitHub SSO 发起登录流程 [替代]
步骤:
1. 打开 https://demo.4gaboards.com/login。
2. 点击「Continue with GitHub」按钮。

预期:
1. 浏览器跳转至 GitHub OAuth 授权页。
2. URL 包含 github.com/login/oauth/authorize 或对应 OIDC 代理。

### 登录页密码可见性切换 [边界]
步骤:
1. 打开 https://demo.4gaboards.com/login。
2. 在「Password」输入框输入任意字符。
3. 点击密码框右侧的「Toggle password visibility」按钮。

预期:
1. 首次点击后，密码框由密文（type="password"）变为明文（type="text"）。
2. 再次点击后恢复为密文状态。

### 已登录用户访问登录页自动跳转 Dashboard [边界]
步骤:
1. 使用有效账号完成登录，处于 Dashboard。
2. 在地址栏输入 https://demo.4gaboards.com/login 并回车。

预期:
1. 页面自动重定向至 https://demo.4gaboards.com/。
2. 展示 Dashboard 内容，不展示登录表单。

### 使用错误密码登录真实账号 [负向]
步骤:
1. 打开 https://demo.4gaboards.com/login。
2. 输入已注册账号的邮箱。
3. 输入错误密码（如将正确密码末尾字符改动）。
4. 点击「Log in」按钮。

预期:
1. 页面展示 Toast 提示："Invalid username or password"。
2. 网络请求返回 HTTP 401 Unauthorized，停留于登录页，不进入 Dashboard。

### 登录时提交空字段被阻止 [负向]
步骤:
1. 打开 https://demo.4gaboards.com/login。
2. 不填写任何字段，直接点击「Log in」按钮。

预期:
1. 浏览器 HTML5 表单验证阻止提交（无网络请求发出）。
2. 「Email or username」输入框获得焦点。

### 登录时只填邮箱、密码为空被阻止 [负向]
步骤:
1. 打开 https://demo.4gaboards.com/login。
2. 在「Email or username」输入框填入有效邮箱。
3. 不填写密码，直接点击「Log in」按钮。

预期:
1. 浏览器 HTML5 表单验证阻止提交。
2. 「Password」输入框获得焦点。

### 注册时使用已被占用的邮箱 [负向]
步骤:
1. 打开 https://demo.4gaboards.com/register。
2. 填写已注册过的邮箱。
3. 填写有效密码并勾选条款复选框。
4. 点击「Register」按钮。

预期:
1. 页面展示 Toast 提示："Email already in use"。
2. 网络请求返回 HTTP 409 Conflict，响应体包含 `"message":"Email already in use"`。

### 注册时不勾选服务条款 [负向]
步骤:
1. 打开 https://demo.4gaboards.com/register。
2. 填写未注册过的邮箱和有效密码。
3. **不勾选**「Accept Terms of Service and Privacy Policy」复选框。
4. 点击「Register」按钮。

预期:
1. 页面展示 Toast 提示："Please accept Terms of Service and Privacy Policy"。
2. 网络请求返回 HTTP 409 Conflict，响应体包含 `"message":"Policy not accepted"`。

### 注册时使用弱密码 [负向]
步骤:
1. 打开 https://demo.4gaboards.com/register。
2. 填写未注册过的邮箱。
3. 在密码框输入弱密码（如纯数字 "123"）。
4. 勾选条款复选框并点击「Register」按钮。

预期:
1. 页面展示 Toast 提示："Please use stronger password"。
2. 网络请求返回 HTTP 409 Conflict，响应体包含 `"message":"Weak password"`。

### 注册时输入无效邮箱格式 [负向]
步骤:
1. 打开 https://demo.4gaboards.com/register。
2. 在邮箱框输入无效格式（如 "not-an-email"）。
3. 填写有效密码并勾选条款复选框。
4. 点击「Register」按钮。

预期:
1. 浏览器 HTML5 email 类型验证阻止提交（无网络请求发出）。
2. 「Email」输入框获得焦点或出现格式校验提示。

## 来源依据
- `docs/README.md#怎么进去：自己注册一个，别用共享账号`: 这是公开演示站，注册是开着的，每个新用户都自动拿到管理员权限，注册完什么都能测
- `docs/README.md#历史遗留`: test123@123.com / cywtad-gIdquh-4sesfy 这个共享账号已经登不进去了（401），别再试
- `docs/README.md#演示实例的已知限制`: 数据每周一 1:55 CET 清空；禁用「修改实例设置」；禁用「修改其他用户的数据」；每个新用户都拿到管理员权限
- `依据通用经验`: 空值验证（邮箱、密码为空）
- `依据通用经验`: 边界值验证（密码长度边界、特殊字符邮箱）
- `依据通用经验`: 无效数据验证（未注册邮箱、错误密码）
- `依据通用经验`: 操作冲突验证（多次连续错误登录导致锁定）
- `docs/README.md#登录`: "登录：邮箱 test123@123.com，密码 cywtad-gIdquh-4sesfy"
- `docs/README.md#怎么进去：自己注册一个，别用共享账号`: "历史遗留：test123@123.com / cywtad-gIdquh-4sesfy 这个共享账号已经登不进去了（401）"
- `docs/README.md#演示实例的已知限制`: "数据每周一 1:55 CET 清空；禁用「修改实例设置」；禁用「修改其他用户的数据」；每个新用户都拿到管理员权限"
- `依据实测观察`: 新注册账号可正常登录；SSO 按钮跳转外部 OAuth；密码可见性切换正常；空字段/弱密码/重复邮箱/未接受条款均有明确提示；已登录访问 /login 和 /register 自动跳转 Dashboard。

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 使用测试账号登录_正向 | readme | - 注册场景：使用未曾注册过的邮箱。 - 浏览器可访问 https://demo.4gaboards.com/，网络畅通。 - 登录场景：拥有已注册成功的账号（邮箱格式如 uc-＜随机＞@example.com，密码含大小写+数字+符号）。 演示实例可正常访问，且已注册有效账号（文档推荐自行注册，共享测试账号已失效） | 1. 打开浏览器并访问 "https://demo.4gaboards.com/login"<br>2. 在邮箱输入框输入已注册的有效邮箱地址<br>3. 在密码输入框输入对应的正确密码<br>4. 点击 "Log in" 按钮<br>1. 打开浏览器并访问 "https://demo.4gaboards.com/register"<br>2. 点击页面上的 "Already have an account? Log in" 链接<br>3. 输入有效邮箱和密码<br>4. 点击 "Log in" 按钮<br>1. 打开登录页面<br>2. 输入有效邮箱和密码<br>3. 勾选 "Remember me" 复选框<br>4. 点击 "Log in" 按钮<br>1. 打开 https://demo.4gaboards.com/login。<br>2. 在「Email or username」输入框填入已注册邮箱。<br>3. 在「Password」输入框填入对应密码。<br>4. 点击「Log in」按钮。<br>1. 打开 https://demo.4gaboards.com/register。<br>2. 点击「Back to login page」按钮。<br>3. 在登录页输入有效邮箱和密码并点击「Log in」。<br>1. 打开 https://demo.4gaboards.com/login。<br>2. 点击「Continue with Google」按钮。<br>1. 打开 https://demo.4gaboards.com/login。<br>2. 点击「Continue with Microsoft」按钮。<br>1. 打开 https://demo.4gaboards.com/login。<br>2. 点击「Continue with GitHub」按钮。 | 1. 成功跳转到 Dashboard 页面<br>2. 页面显示默认项目 "Getting started" 和看板 "Learn 4ga Boards"<br>1. 成功跳转到登录页面<br>2. 输入凭据后成功登录并进入 Dashboard<br>1. 成功登录进入 Dashboard<br>2. 在 cookie 有效期内再次访问时自动保持登录状态<br>1. 页面跳转至 https://demo.4gaboards.com/（Dashboard）。<br>2. Dashboard 展示默认项目「Getting started」及看板「Learn 4ga Boards」。<br>3. 顶部导航栏展示用户简称及设置入口，网络请求返回 200 与有效 JWT token。<br>1. 页面从 /register 返回 /login。<br>2. 成功登录后进入 Dashboard。<br>1. 浏览器跳转至 Google OAuth 授权页（accounts.google.com）。<br>2. 页面标题包含 "Sign in"，展示 4ga Boards 应用名称及下一步操作指引。<br>1. 浏览器跳转至 Microsoft 身份提供者授权页。<br>2. URL 包含 login.microsoftonline.com 或对应 OIDC 代理。<br>1. 浏览器跳转至 GitHub OAuth 授权页。<br>2. URL 包含 github.com/login/oauth/authorize 或对应 OIDC 代理。 | `docs/README.md#怎么进去：自己注册一个，别用共享账号`: 这是公开演示站，注册是开着的，每个新用户都自动拿到管理员权限，注册完什么都能测<br>`docs/README.md#历史遗留`: test123@123.com / cywtad-gIdquh-4sesfy 这个共享账号已经登不进去了（401），别再试<br>`docs/README.md#演示实例的已知限制`: 数据每周一 1:55 CET 清空；禁用「修改实例设置」；禁用「修改其他用户的数据」；每个新用户都拿到管理员权限<br>`docs/README.md#登录`: "登录：邮箱 test123@123.com，密码 cywtad-gIdquh-4sesfy"<br>`docs/README.md#怎么进去：自己注册一个，别用共享账号`: "历史遗留：test123@123.com / cywtad-gIdquh-4sesfy 这个共享账号已经登不进去了（401）"<br>`docs/README.md#演示实例的已知限制`: "数据每周一 1:55 CET 清空；禁用「修改实例设置」；禁用「修改其他用户的数据」；每个新用户都拿到管理员权限"<br>`依据通用经验`: 空值验证（邮箱、密码为空）<br>`依据通用经验`: 边界值验证（密码长度边界、特殊字符邮箱）<br>`依据通用经验`: 无效数据验证（未注册邮箱、错误密码）<br>`依据通用经验`: 操作冲突验证（多次连续错误登录导致锁定） |
| 使用测试账号登录_反向 | readme | - 注册场景：使用未曾注册过的邮箱。 - 浏览器可访问 https://demo.4gaboards.com/，网络畅通。 - 登录场景：拥有已注册成功的账号（邮箱格式如 uc-＜随机＞@example.com，密码含大小写+数字+符号）。 演示实例可正常访问，且已注册有效账号（文档推荐自行注册，共享测试账号已失效） | 1. 打开登录页面<br>2. 输入包含 "+" 号的邮箱（如 "user+tag@example.com"）<br>3. 输入对应密码<br>4. 点击 "Log in" 按钮<br>1. 打开登录页面<br>2. 输入有效邮箱<br>3. 输入最小允许长度（如 8 位）或最大允许长度的密码<br>4. 点击 "Log in" 按钮<br>1. 打开登录页面<br>2. 在邮箱输入框输入 "test123@123.com"<br>3. 在密码输入框输入 "cywtad-gIdquh-4sesfy"<br>4. 点击 "Log in" 按钮<br>1. 打开登录页面<br>2. 输入有效的注册邮箱<br>3. 输入与邮箱不匹配的错误密码<br>4. 点击 "Log in" 按钮<br>1. 打开登录页面<br>2. 输入系统中不存在的邮箱地址<br>3. 输入任意密码<br>4. 点击 "Log in" 按钮<br>1. 打开登录页面<br>2. 将邮箱输入框留空<br>3. 在密码输入框输入任意值<br>4. 点击 "Log in" 按钮<br>1. 打开登录页面<br>2. 在邮箱输入框输入有效邮箱<br>3. 将密码输入框留空<br>4. 点击 "Log in" 按钮<br>1. 打开登录页面<br>2. 输入有效邮箱<br>3. 连续输入错误密码并点击登录（重复 5-10 次）<br>4. 最后一次输入正确密码并点击登录<br>1. 打开 https://demo.4gaboards.com/login。<br>2. 在「Password」输入框输入任意字符。<br>3. 点击密码框右侧的「Toggle password visibility」按钮。<br>1. 使用有效账号完成登录，处于 Dashboard。<br>2. 在地址栏输入 https://demo.4gaboards.com/login 并回车。<br>1. 打开 https://demo.4gaboards.com/login。<br>2. 输入已注册账号的邮箱。<br>3. 输入错误密码（如将正确密码末尾字符改动）。<br>4. 点击「Log in」按钮。<br>1. 打开 https://demo.4gaboards.com/login。<br>2. 不填写任何字段，直接点击「Log in」按钮。<br>1. 打开 https://demo.4gaboards.com/login。<br>2. 在「Email or username」输入框填入有效邮箱。<br>3. 不填写密码，直接点击「Log in」按钮。<br>1. 打开 https://demo.4gaboards.com/register。<br>2. 填写已注册过的邮箱。<br>3. 填写有效密码并勾选条款复选框。<br>4. 点击「Register」按钮。<br>1. 打开 https://demo.4gaboards.com/register。<br>2. 填写未注册过的邮箱和有效密码。<br>3. **不勾选**「Accept Terms of Service and Privacy Policy」复选框。<br>4. 点击「Register」按钮。<br>1. 打开 https://demo.4gaboards.com/register。<br>2. 填写未注册过的邮箱。<br>3. 在密码框输入弱密码（如纯数字 "123"）。<br>4. 勾选条款复选框并点击「Register」按钮。<br>1. 打开 https://demo.4gaboards.com/register。<br>2. 在邮箱框输入无效格式（如 "not-an-email"）。<br>3. 填写有效密码并勾选条款复选框。<br>4. 点击「Register」按钮。 | 1. 系统正常解析该邮箱格式并尝试验证凭据<br>1. 系统正常接收密码并尝试验证凭据<br>1. 登录失败并返回 401 未授权错误<br>2. 页面提示邮箱或密码无效<br>1. 登录失败<br>2. 提示 "Invalid email or password" 或同类错误信息，不暴露具体是哪项错误<br>1. 登录失败<br>2. 提示邮箱或密码错误，不泄露该邮箱是否已注册<br>1. 登录按钮置灰不可点击，或提交后提示 "Email is required"<br>1. 登录按钮置灰不可点击，或提交后提示 "Password is required"<br>1. 在多次失败后账号被临时锁定或触发验证码<br>2. 提示 "Too many failed attempts, please try again later" 或同类信息<br>1. 首次点击后，密码框由密文（type="password"）变为明文（type="text"）。<br>2. 再次点击后恢复为密文状态。<br>1. 页面自动重定向至 https://demo.4gaboards.com/。<br>2. 展示 Dashboard 内容，不展示登录表单。<br>1. 页面展示 Toast 提示："Invalid username or password"。<br>2. 网络请求返回 HTTP 401 Unauthorized，停留于登录页，不进入 Dashboard。<br>1. 浏览器 HTML5 表单验证阻止提交（无网络请求发出）。<br>2. 「Email or username」输入框获得焦点。<br>1. 浏览器 HTML5 表单验证阻止提交。<br>2. 「Password」输入框获得焦点。<br>1. 页面展示 Toast 提示："Email already in use"。<br>2. 网络请求返回 HTTP 409 Conflict，响应体包含 `"message":"Email already in use"`。<br>1. 页面展示 Toast 提示："Please accept Terms of Service and Privacy Policy"。<br>2. 网络请求返回 HTTP 409 Conflict，响应体包含 `"message":"Policy not accepted"`。<br>1. 页面展示 Toast 提示："Please use stronger password"。<br>2. 网络请求返回 HTTP 409 Conflict，响应体包含 `"message":"Weak password"`。<br>1. 浏览器 HTML5 email 类型验证阻止提交（无网络请求发出）。<br>2. 「Email」输入框获得焦点或出现格式校验提示。 | `docs/README.md#怎么进去：自己注册一个，别用共享账号`: 这是公开演示站，注册是开着的，每个新用户都自动拿到管理员权限，注册完什么都能测<br>`docs/README.md#历史遗留`: test123@123.com / cywtad-gIdquh-4sesfy 这个共享账号已经登不进去了（401），别再试<br>`docs/README.md#演示实例的已知限制`: 数据每周一 1:55 CET 清空；禁用「修改实例设置」；禁用「修改其他用户的数据」；每个新用户都拿到管理员权限<br>`docs/README.md#登录`: "登录：邮箱 test123@123.com，密码 cywtad-gIdquh-4sesfy"<br>`docs/README.md#怎么进去：自己注册一个，别用共享账号`: "历史遗留：test123@123.com / cywtad-gIdquh-4sesfy 这个共享账号已经登不进去了（401）"<br>`docs/README.md#演示实例的已知限制`: "数据每周一 1:55 CET 清空；禁用「修改实例设置」；禁用「修改其他用户的数据」；每个新用户都拿到管理员权限"<br>`依据通用经验`: 空值验证（邮箱、密码为空）<br>`依据通用经验`: 边界值验证（密码长度边界、特殊字符邮箱）<br>`依据通用经验`: 无效数据验证（未注册邮箱、错误密码）<br>`依据通用经验`: 操作冲突验证（多次连续错误登录导致锁定） |
