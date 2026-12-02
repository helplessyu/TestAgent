# 修改邮箱地址
by: case_designer, case_prospector
功能点编码: fu-settings-edit-email

## 关联功能
- 编码: fu-settings-edit-email
- 模块: For Users
- 依赖前置功能点: fc-account-local-login

## 前置条件
用户已登录，且当前处于 Settings 页面的 Account 板块。
用户已登录，位于 Settings > Account 页面

## 用例列表

### 正确修改邮箱地址 [正向]
步骤:
1. 在 Account 页面中，点击 "Edit Email"。
2. 输入新的有效邮箱地址。
3. 输入当前密码进行验证。
4. 点击 Save 确认。

预期:
1. 系统提示邮箱修改成功。
2. 用户资料中邮箱地址更新为新地址。
3. 下次登录时可以使用新邮箱地址。

### 输入格式错误的邮箱 [边界]
步骤:
1. 在邮箱输入框中输入不包含 @ 符号或域名不完整的字符串。
2. 尝试保存。

预期:
1. 系统提示邮箱格式不正确，拒绝保存。

### 输入已存在的邮箱地址 [边界]
步骤:
1. 输入系统中已被其他账户占用的邮箱地址。
2. 尝试保存。

预期:
1. 系统提示该邮箱已被使用，拒绝修改。

### 未输入当前密码 [边界]
步骤:
1. 输入新邮箱地址，但不填写当前密码验证字段。
2. 尝试保存。

预期:
1. 系统提示需要输入当前密码以确认身份，拒绝保存。

### 未登录用户尝试修改邮箱 [负向]
步骤:
1. 未登录用户直接访问 /settings/account 并修改邮箱。

预期:
1. 系统重定向到登录页面。

### 修改邮箱地址 [正向]
步骤:
1. 在 Account 页面，点击 "Edit Email" 按钮
2. 在弹出的输入框中输入新邮箱地址
3. 点击保存

预期:
1. 邮箱编辑弹窗/输入框出现
2. 新邮箱地址显示在输入框中
3. 邮箱更新成功，可能提示需要验证

### 修改为已存在的邮箱 [边界]
步骤:
1. 输入另一个已注册用户的邮箱地址
2. 点击保存

预期:
1. 系统提示该邮箱已被使用

### 输入无效邮箱格式 [负向]
步骤:
1. 输入无效格式如 "not-an-email" 或 "abc@"
2. 点击保存

预期:
1. 系统提示邮箱格式无效，拒绝保存

## 来源依据
- `docs/For_Users/settings.md#Account`: "Here you can change your username and/or e-mail adress. For both changes you will need to input your current password."
- `依据通用经验`: 格式校验、邮箱唯一性、密码验证、未登录访问。
- `docs/For_Users/settings.md#Account`: "Click Edit Email to update your email address"
- `依据实测观察`: Account 页面显示当前邮箱和 Edit Email 按钮

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 修改邮箱地址_正向 | for_users | 用户已登录，且当前处于 Settings 页面的 Account 板块。 用户已登录，位于 Settings ＞ Account 页面 | 1. 在 Account 页面中，点击 "Edit Email"。<br>2. 输入新的有效邮箱地址。<br>3. 输入当前密码进行验证。<br>4. 点击 Save 确认。<br>1. 在 Account 页面，点击 "Edit Email" 按钮<br>2. 在弹出的输入框中输入新邮箱地址<br>3. 点击保存 | 1. 系统提示邮箱修改成功。<br>2. 用户资料中邮箱地址更新为新地址。<br>3. 下次登录时可以使用新邮箱地址。<br>1. 邮箱编辑弹窗/输入框出现<br>2. 新邮箱地址显示在输入框中<br>3. 邮箱更新成功，可能提示需要验证 | `docs/For_Users/settings.md#Account`: "Here you can change your username and/or e-mail adress. For both changes you will need to input your current password."<br>`docs/For_Users/settings.md#Account`: "Click Edit Email to update your email address"<br>`依据通用经验`: 格式校验、邮箱唯一性、密码验证、未登录访问。 |
| 修改邮箱地址_反向 | for_users | 用户已登录，且当前处于 Settings 页面的 Account 板块。 用户已登录，位于 Settings ＞ Account 页面 | 1. 在邮箱输入框中输入不包含 @ 符号或域名不完整的字符串。<br>2. 尝试保存。<br>1. 输入系统中已被其他账户占用的邮箱地址。<br>2. 尝试保存。<br>1. 输入新邮箱地址，但不填写当前密码验证字段。<br>2. 尝试保存。<br>1. 未登录用户直接访问 /settings/account 并修改邮箱。<br>1. 输入另一个已注册用户的邮箱地址<br>2. 点击保存<br>1. 输入无效格式如 "not-an-email" 或 "abc@"<br>2. 点击保存 | 1. 系统提示邮箱格式不正确，拒绝保存。<br>1. 系统提示该邮箱已被使用，拒绝修改。<br>1. 系统提示需要输入当前密码以确认身份，拒绝保存。<br>1. 系统重定向到登录页面。<br>1. 系统提示该邮箱已被使用<br>1. 系统提示邮箱格式无效，拒绝保存 | `docs/For_Users/settings.md#Account`: "Here you can change your username and/or e-mail adress. For both changes you will need to input your current password."<br>`docs/For_Users/settings.md#Account`: "Click Edit Email to update your email address"<br>`依据通用经验`: 格式校验、邮箱唯一性、密码验证、未登录访问。 |
