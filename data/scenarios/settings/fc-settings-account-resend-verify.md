# 重新发送邮箱验证
by: case_designer, case_prospector
功能点编码: fc-settings-account-resend-verify

## 关联功能
- 编码: fc-settings-account-resend-verify
- 模块: settings
- 依赖前置功能点: fc-account-local-login

## 前置条件
用户已登录系统，且当前账号邮箱状态为未验证（not verified）。
用户已登录系统，且当前账户邮箱尚未完成验证。

## 用例列表

### 主流程 - 重新发送验证邮件 [正向]
步骤:
1. 用户点击顶部用户头像下拉菜单中的 Settings
2. 在左侧边栏点击 Account 进入 Account 页面
3. 点击 Resend Verification Email 按钮
4. 查看系统提示

预期:
1. 进入 Account 设置页
2. Resend Verification Email 按钮可点击
3. 系统提示验证邮件已发送
4. 用户邮箱收到新的验证邮件

### 直接 URL 访问后重发 [替代]
步骤:
1. 用户在浏览器地址栏直接输入 /settings/account 并访问
2. 点击 Resend Verification Email 按钮

预期:
1. 直接进入 Account 设置页
2. 验证邮件重新发送成功并提示

### 连续快速点击 [边界]
步骤:
1. 用户在 Account 页面连续快速点击 Resend Verification Email 按钮多次

预期:
1. 系统对首次点击发送邮件并给出成功提示
2. 后续点击被防抖处理，提示已发送或请稍后再试，不重复发送大量邮件

### 未登录访问 [负向]
步骤:
1. 未登录用户直接访问 /settings/account
2. 尝试点击 Resend Verification Email

预期:
1. 页面被重定向至登录页

### 已验证邮箱再次请求 [负向]
步骤:
1. 邮箱已验证的用户进入 Account 页面
2. 查看是否仍存在 Resend Verification Email 按钮并尝试点击

预期:
1. Resend Verification Email 按钮不可见或处于禁用状态
2. 若可见且点击，系统提示邮箱已验证，无需再次发送

### 从 Account 页面触发重新发送验证邮件 [正向]
步骤:
1. 登录未验证邮箱的账号
2. 进入 Settings > Account 页面
3. 观察邮箱状态显示为 "(not verified)"
4. 查找并点击 "Resend Verification Email" 或相关重发入口

预期:
1. Account 页面正确显示当前邮箱及未验证状态
2. 系统提供重新发送验证邮件的入口
3. 点击后系统提示验证邮件已发送

### 已验证邮箱账号尝试重发验证邮件 [边界]
步骤:
1. 登录已验证邮箱的账号
2. 进入 Settings > Account 页面

预期:
1. 页面不显示 "Resend Verification Email" 入口或该入口为禁用状态

### 未登录状态下请求重发验证邮件 [负向]
步骤:
1. 在未登录状态下尝试访问账号设置页面

预期:
1. 页面重定向至登录页，未授权用户无法请求重发验证邮件

## 来源依据
- `docs/For_Users/settings.md#Account`: "Here you can change your username and/or e-mail adress. For both changes you will need to input your current password."
- `依据通用经验`: 连续快速点击应防刷；已验证状态不应再显示重发按钮
- `依据实测观察`: Account 页面显示邮箱未验证状态 "test_qvzu_001@example.com (not verified)"，当前 UI 未直接展示 Resend Verification Email 按钮，可能存在于通知中心或注册后的引导流程中

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 重新发送邮箱验证_正向 | settings | 用户已登录系统，且当前账号邮箱状态为未验证（not verified）。 用户已登录系统，且当前账户邮箱尚未完成验证。 | 1. 用户点击顶部用户头像下拉菜单中的 Settings<br>2. 在左侧边栏点击 Account 进入 Account 页面<br>3. 点击 Resend Verification Email 按钮<br>4. 查看系统提示<br>1. 用户在浏览器地址栏直接输入 /settings/account 并访问<br>2. 点击 Resend Verification Email 按钮<br>1. 登录未验证邮箱的账号<br>2. 进入 Settings ＞ Account 页面<br>3. 观察邮箱状态显示为 "(not verified)"<br>4. 查找并点击 "Resend Verification Email" 或相关重发入口 | 1. 进入 Account 设置页<br>2. Resend Verification Email 按钮可点击<br>3. 系统提示验证邮件已发送<br>4. 用户邮箱收到新的验证邮件<br>1. 直接进入 Account 设置页<br>2. 验证邮件重新发送成功并提示<br>1. Account 页面正确显示当前邮箱及未验证状态<br>2. 系统提供重新发送验证邮件的入口<br>3. 点击后系统提示验证邮件已发送 | `docs/For_Users/settings.md#Account`: "Here you can change your username and/or e-mail adress. For both changes you will need to input your current password."<br>`依据通用经验`: 连续快速点击应防刷；已验证状态不应再显示重发按钮 |
| 重新发送邮箱验证_反向 | settings | 用户已登录系统，且当前账号邮箱状态为未验证（not verified）。 用户已登录系统，且当前账户邮箱尚未完成验证。 | 1. 用户在 Account 页面连续快速点击 Resend Verification Email 按钮多次<br>1. 未登录用户直接访问 /settings/account<br>2. 尝试点击 Resend Verification Email<br>1. 邮箱已验证的用户进入 Account 页面<br>2. 查看是否仍存在 Resend Verification Email 按钮并尝试点击<br>1. 登录已验证邮箱的账号<br>2. 进入 Settings ＞ Account 页面<br>1. 在未登录状态下尝试访问账号设置页面 | 1. 系统对首次点击发送邮件并给出成功提示<br>2. 后续点击被防抖处理，提示已发送或请稍后再试，不重复发送大量邮件<br>1. 页面被重定向至登录页<br>1. Resend Verification Email 按钮不可见或处于禁用状态<br>2. 若可见且点击，系统提示邮箱已验证，无需再次发送<br>1. 页面不显示 "Resend Verification Email" 入口或该入口为禁用状态<br>1. 页面重定向至登录页，未授权用户无法请求重发验证邮件 | `docs/For_Users/settings.md#Account`: "Here you can change your username and/or e-mail adress. For both changes you will need to input your current password."<br>`依据通用经验`: 连续快速点击应防刷；已验证状态不应再显示重发按钮 |
