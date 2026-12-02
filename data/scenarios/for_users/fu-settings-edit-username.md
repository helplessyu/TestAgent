# 修改用户名
by: case_designer, case_prospector
功能点编码: fu-settings-edit-username

## 关联功能
- 编码: fu-settings-edit-username
- 模块: For Users
- 依赖前置功能点: fc-account-local-login

## 前置条件
用户已登录，且当前处于 Settings 页面的 Account 板块。
用户已登录，位于 Settings > Account 页面

## 用例列表

### 正确修改用户名 [正向]
步骤:
1. 在 Account 页面中，点击 "Edit Username"。
2. 输入新的用户名。
3. 输入当前密码进行验证。
4. 点击 Save 确认。

预期:
1. 系统提示用户名修改成功。
2. 用户资料中用户名更新，顶部导航栏等位置同步显示新用户名。

### 输入已被占用的用户名 [边界]
步骤:
1. 输入系统中已存在的其他用户的用户名。
2. 尝试保存。

预期:
1. 系统提示该用户名已被使用，拒绝修改。

### 输入非法字符的用户名 [边界]
步骤:
1. 输入包含特殊字符（如 @#$% 空格）的用户名。

预期:
1. 系统提示用户名包含非法字符，拒绝保存（或自动过滤）。

### 输入过短或过长的用户名 [边界]
步骤:
1. 输入少于系统要求最小长度或超过最大长度的用户名。

预期:
1. 系统提示用户名长度不符合要求。

### 未登录用户尝试修改用户名 [负向]
步骤:
1. 未登录用户直接访问 /settings/account 修改用户名。

预期:
1. 系统重定向到登录页面。

### 设置用户名 [正向]
步骤:
1. 在 Account 页面，点击 "Edit Username" 按钮
2. 在弹出的输入框中输入用户名
3. 点击保存

预期:
1. 用户名编辑弹窗/输入框出现
2. 新用户名显示在输入框中
3. 用户名更新成功

### 修改为已存在的用户名 [边界]
步骤:
1. 输入另一个已注册用户的用户名
2. 点击保存

预期:
1. 系统提示该用户名已被使用

### 输入无效用户名格式 [负向]
步骤:
1. 输入包含特殊字符或空格的用户名
2. 点击保存

预期:
1. 系统提示用户名格式无效，拒绝保存

## 来源依据
- `docs/For_Users/settings.md#Account`: "Here you can change your username and/or e-mail adress. For both changes you will need to input your current password."
- `依据通用经验`: 唯一性校验、非法字符、长度限制、未登录访问。
- `docs/For_Users/settings.md#Account`: "Click Edit Username to set or change your username"
- `依据实测观察`: Account 页面显示 "Username: not set" 和 Edit Username 按钮

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 修改用户名_正向 | for_users | 用户已登录，且当前处于 Settings 页面的 Account 板块。 用户已登录，位于 Settings ＞ Account 页面 | 1. 在 Account 页面中，点击 "Edit Username"。<br>2. 输入新的用户名。<br>3. 输入当前密码进行验证。<br>4. 点击 Save 确认。<br>1. 在 Account 页面，点击 "Edit Username" 按钮<br>2. 在弹出的输入框中输入用户名<br>3. 点击保存 | 1. 系统提示用户名修改成功。<br>2. 用户资料中用户名更新，顶部导航栏等位置同步显示新用户名。<br>1. 用户名编辑弹窗/输入框出现<br>2. 新用户名显示在输入框中<br>3. 用户名更新成功 | `docs/For_Users/settings.md#Account`: "Here you can change your username and/or e-mail adress. For both changes you will need to input your current password."<br>`docs/For_Users/settings.md#Account`: "Click Edit Username to set or change your username"<br>`依据通用经验`: 唯一性校验、非法字符、长度限制、未登录访问。 |
| 修改用户名_反向 | for_users | 用户已登录，且当前处于 Settings 页面的 Account 板块。 用户已登录，位于 Settings ＞ Account 页面 | 1. 输入系统中已存在的其他用户的用户名。<br>2. 尝试保存。<br>1. 输入包含特殊字符（如 @#$% 空格）的用户名。<br>1. 输入少于系统要求最小长度或超过最大长度的用户名。<br>1. 未登录用户直接访问 /settings/account 修改用户名。<br>1. 输入另一个已注册用户的用户名<br>2. 点击保存<br>1. 输入包含特殊字符或空格的用户名<br>2. 点击保存 | 1. 系统提示该用户名已被使用，拒绝修改。<br>1. 系统提示用户名包含非法字符，拒绝保存（或自动过滤）。<br>1. 系统提示用户名长度不符合要求。<br>1. 系统重定向到登录页面。<br>1. 系统提示该用户名已被使用<br>1. 系统提示用户名格式无效，拒绝保存 | `docs/For_Users/settings.md#Account`: "Here you can change your username and/or e-mail adress. For both changes you will need to input your current password."<br>`docs/For_Users/settings.md#Account`: "Click Edit Username to set or change your username"<br>`依据通用经验`: 唯一性校验、非法字符、长度限制、未登录访问。 |
