# 访问演示实例
by: case_designer, case_prospector
功能点编码: readme-demo-access

## 关联功能
- 编码: readme-demo-access
- 模块: README
- 依赖前置功能点: fc-account-local-login

## 前置条件
- 未登录状态：无有效登录态 Cookie/Token；已登录状态：持有刚注册并登录成功的有效 Token。
- 浏览器可访问互联网，HTTPS 连接正常。
设备已连接互联网且浏览器可用

## 用例列表

### 通过浏览器正常访问演示实例 [正向]
步骤:
1. 打开浏览器
2. 在地址栏输入 "https://demo.4gaboards.com/"
3. 按回车键访问

预期:
1. 页面成功加载，HTTP 状态码返回 200
2. 页面显示登录或注册入口
3. 页面响应时间在 5 秒以内

### 通过 HTTP 协议自动重定向访问 [替代]
步骤:
1. 打开浏览器
2. 在地址栏输入 "http://demo.4gaboards.com/"
3. 按回车键访问

预期:
1. 浏览器自动重定向到 HTTPS 地址
2. 页面成功加载并显示登录或注册入口

### 通过不同浏览器访问 [替代]
步骤:
1. 分别使用 Chrome、Firefox、Safari、Edge 浏览器
2. 在各浏览器地址栏输入 "https://demo.4gaboards.com/" 并访问

预期:
1. 各浏览器均能正常加载页面
2. 页面布局和功能入口在各浏览器中一致显示

### 弱网环境访问 [边界]
步骤:
1. 模拟 3G 或弱网网络环境
2. 在浏览器中访问 "https://demo.4gaboards.com/"

预期:
1. 页面在 30 秒超时时间内完成加载
2. 无脚本错误或页面崩溃

### 访问错误域名 [负向]
步骤:
1. 在浏览器地址栏输入无法解析的域名（如 "https://demo.4gaboards.com.invalid"）
2. 按回车键访问

预期:
1. 浏览器提示域名解析失败或无法访问此网站

### 访问不存在的子路径 [负向]
步骤:
1. 在浏览器地址栏输入 "https://demo.4gaboards.com/nonexistent-page"
2. 按回车键访问

预期:
1. 服务器返回 404 状态码
2. 页面显示友好的不存在提示信息

### 网络断开时访问 [负向]
步骤:
1. 断开设备的网络连接
2. 在浏览器中访问 "https://demo.4gaboards.com/"

预期:
1. 浏览器提示网络错误或无网络连接

### 未登录用户访问演示实例首页 [正向]
步骤:
1. 在浏览器地址栏输入 https://demo.4gaboards.com/ 并回车。
2. 等待页面加载完成。

预期:
1. 页面 URL 为 https://demo.4gaboards.com/login。
2. 页面展示登录表单，包含「Email or username」输入框、「Password」输入框、「Log in」按钮。
3. 页面同时展示 SSO 登录按钮（Google、Microsoft、GitHub）以及「Create an account」注册入口。

### 未登录用户直接访问注册页路径 [替代]
步骤:
1. 在浏览器地址栏输入 https://demo.4gaboards.com/register 并回车。
2. 等待页面加载完成。

预期:
1. 页面 URL 为 https://demo.4gaboards.com/register。
2. 页面展示注册表单，包含「Email」输入框、「Password」输入框、条款复选框及「Register」按钮。

### 已登录用户访问演示实例首页 [边界]
步骤:
1. 使用有效账号完成登录，进入 Dashboard。
2. 在浏览器地址栏再次输入 https://demo.4gaboards.com/ 并回车。

预期:
1. 页面 URL 保持为 https://demo.4gaboards.com/。
2. 页面展示 Dashboard，包含侧边栏项目列表（默认展示 "Getting started" 项目及 "Learn 4ga Boards" 看板）。

### 已登录用户访问登录页自动跳转 [边界]
步骤:
1. 使用有效账号完成登录，处于 Dashboard 页面。
2. 在浏览器地址栏输入 https://demo.4gaboards.com/login 并回车。

预期:
1. 页面 URL 自动重定向至 https://demo.4gaboards.com/（Dashboard）。
2. 不展示登录表单，直接展示 Dashboard 内容。

### 已登录用户访问注册页自动跳转 [边界]
步骤:
1. 使用有效账号完成登录，处于 Dashboard 页面。
2. 在浏览器地址栏输入 https://demo.4gaboards.com/register 并回车。

预期:
1. 页面 URL 自动重定向至 https://demo.4gaboards.com/（Dashboard）。
2. 不展示注册表单，直接展示 Dashboard 内容。

### 使用已失效共享测试账号尝试登录 [负向]
步骤:
1. 在登录页输入邮箱 test123@123.com、密码 cywtad-gIdquh-4sesfy。
2. 点击「Log in」按钮。

预期:
1. 页面展示 Toast 提示："Invalid username or password"。
2. 网络请求返回 HTTP 401 Unauthorized，响应体包含 `"code":"E_UNAUTHORIZED"`。
3. 页面停留在登录页，未跳转到 Dashboard。

## 来源依据
- `docs/README.md#测试网址`: 测试网址：https://demo.4gaboards.com/
- `docs/README.md#演示实例的已知限制`: 数据每周一 1:55 CET 清空；禁用「修改实例设置」；禁用「修改其他用户的数据」；每个新用户都拿到管理员权限
- `依据通用经验`: 弱网环境访问边界验证
- `依据通用经验`: 错误域名与不存在路径的异常响应验证
- `依据通用经验`: 网络断开时的访问异常验证
- `docs/README.md#测试网址`: "测试网址：https://demo.4gaboards.com/"
- `docs/README.md#怎么进去：自己注册一个，别用共享账号`: "历史遗留：test123@123.com / cywtad-gIdquh-4sesfy 这个共享账号已经登不进去了（401），别再试。"
- `docs/README.md#演示实例的已知限制`: "数据每周一 1:55 CET 清空；禁用「修改实例设置」；禁用「修改其他用户的数据」；每个新用户都拿到管理员权限"
- `依据实测观察`: 未登录访问 / 重定向到 /login；已登录访问 /login 和 /register 均重定向到 /；旧共享账号返回 401。

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 访问演示实例_正向 | readme | - 未登录状态：无有效登录态 Cookie/Token；已登录状态：持有刚注册并登录成功的有效 Token。 - 浏览器可访问互联网，HTTPS 连接正常。 设备已连接互联网且浏览器可用 | 1. 打开浏览器<br>2. 在地址栏输入 "https://demo.4gaboards.com/"<br>3. 按回车键访问<br>1. 打开浏览器<br>2. 在地址栏输入 "http://demo.4gaboards.com/"<br>3. 按回车键访问<br>1. 分别使用 Chrome、Firefox、Safari、Edge 浏览器<br>2. 在各浏览器地址栏输入 "https://demo.4gaboards.com/" 并访问<br>1. 在浏览器地址栏输入 https://demo.4gaboards.com/ 并回车。<br>2. 等待页面加载完成。<br>1. 在浏览器地址栏输入 https://demo.4gaboards.com/register 并回车。<br>2. 等待页面加载完成。 | 1. 页面成功加载，HTTP 状态码返回 200<br>2. 页面显示登录或注册入口<br>3. 页面响应时间在 5 秒以内<br>1. 浏览器自动重定向到 HTTPS 地址<br>2. 页面成功加载并显示登录或注册入口<br>1. 各浏览器均能正常加载页面<br>2. 页面布局和功能入口在各浏览器中一致显示<br>1. 页面 URL 为 https://demo.4gaboards.com/login。<br>2. 页面展示登录表单，包含「Email or username」输入框、「Password」输入框、「Log in」按钮。<br>3. 页面同时展示 SSO 登录按钮（Google、Microsoft、GitHub）以及「Create an account」注册入口。<br>1. 页面 URL 为 https://demo.4gaboards.com/register。<br>2. 页面展示注册表单，包含「Email」输入框、「Password」输入框、条款复选框及「Register」按钮。 | `docs/README.md#测试网址`: 测试网址：https://demo.4gaboards.com/<br>`docs/README.md#演示实例的已知限制`: 数据每周一 1:55 CET 清空；禁用「修改实例设置」；禁用「修改其他用户的数据」；每个新用户都拿到管理员权限<br>`docs/README.md#测试网址`: "测试网址：https://demo.4gaboards.com/"<br>`docs/README.md#怎么进去：自己注册一个，别用共享账号`: "历史遗留：test123@123.com / cywtad-gIdquh-4sesfy 这个共享账号已经登不进去了（401），别再试。"<br>`docs/README.md#演示实例的已知限制`: "数据每周一 1:55 CET 清空；禁用「修改实例设置」；禁用「修改其他用户的数据」；每个新用户都拿到管理员权限"<br>`依据通用经验`: 弱网环境访问边界验证<br>`依据通用经验`: 错误域名与不存在路径的异常响应验证<br>`依据通用经验`: 网络断开时的访问异常验证 |
| 访问演示实例_反向 | readme | - 未登录状态：无有效登录态 Cookie/Token；已登录状态：持有刚注册并登录成功的有效 Token。 - 浏览器可访问互联网，HTTPS 连接正常。 设备已连接互联网且浏览器可用 | 1. 模拟 3G 或弱网网络环境<br>2. 在浏览器中访问 "https://demo.4gaboards.com/"<br>1. 在浏览器地址栏输入无法解析的域名（如 "https://demo.4gaboards.com.invalid"）<br>2. 按回车键访问<br>1. 在浏览器地址栏输入 "https://demo.4gaboards.com/nonexistent-page"<br>2. 按回车键访问<br>1. 断开设备的网络连接<br>2. 在浏览器中访问 "https://demo.4gaboards.com/"<br>1. 使用有效账号完成登录，进入 Dashboard。<br>2. 在浏览器地址栏再次输入 https://demo.4gaboards.com/ 并回车。<br>1. 使用有效账号完成登录，处于 Dashboard 页面。<br>2. 在浏览器地址栏输入 https://demo.4gaboards.com/login 并回车。<br>1. 使用有效账号完成登录，处于 Dashboard 页面。<br>2. 在浏览器地址栏输入 https://demo.4gaboards.com/register 并回车。<br>1. 在登录页输入邮箱 test123@123.com、密码 cywtad-gIdquh-4sesfy。<br>2. 点击「Log in」按钮。 | 1. 页面在 30 秒超时时间内完成加载<br>2. 无脚本错误或页面崩溃<br>1. 浏览器提示域名解析失败或无法访问此网站<br>1. 服务器返回 404 状态码<br>2. 页面显示友好的不存在提示信息<br>1. 浏览器提示网络错误或无网络连接<br>1. 页面 URL 保持为 https://demo.4gaboards.com/。<br>2. 页面展示 Dashboard，包含侧边栏项目列表（默认展示 "Getting started" 项目及 "Learn 4ga Boards" 看板）。<br>1. 页面 URL 自动重定向至 https://demo.4gaboards.com/（Dashboard）。<br>2. 不展示登录表单，直接展示 Dashboard 内容。<br>1. 页面 URL 自动重定向至 https://demo.4gaboards.com/（Dashboard）。<br>2. 不展示注册表单，直接展示 Dashboard 内容。<br>1. 页面展示 Toast 提示："Invalid username or password"。<br>2. 网络请求返回 HTTP 401 Unauthorized，响应体包含 `"code":"E_UNAUTHORIZED"`。<br>3. 页面停留在登录页，未跳转到 Dashboard。 | `docs/README.md#测试网址`: 测试网址：https://demo.4gaboards.com/<br>`docs/README.md#演示实例的已知限制`: 数据每周一 1:55 CET 清空；禁用「修改实例设置」；禁用「修改其他用户的数据」；每个新用户都拿到管理员权限<br>`docs/README.md#测试网址`: "测试网址：https://demo.4gaboards.com/"<br>`docs/README.md#怎么进去：自己注册一个，别用共享账号`: "历史遗留：test123@123.com / cywtad-gIdquh-4sesfy 这个共享账号已经登不进去了（401），别再试。"<br>`docs/README.md#演示实例的已知限制`: "数据每周一 1:55 CET 清空；禁用「修改实例设置」；禁用「修改其他用户的数据」；每个新用户都拿到管理员权限"<br>`依据通用经验`: 弱网环境访问边界验证<br>`依据通用经验`: 错误域名与不存在路径的异常响应验证<br>`依据通用经验`: 网络断开时的访问异常验证 |
