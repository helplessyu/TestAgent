# 修改密码
by: case_designer, case_prospector
功能点编码: fu-settings-change-password

## 关联功能
- 编码: fu-settings-change-password
- 模块: For Users
- 依赖前置功能点: fc-account-local-login

## 前置条件
用户已登录，且当前处于 Settings 页面的 Authentication 板块。
用户已登录，位于 Settings > Authentication 页面

## 用例列表

### 正确修改密码 [正向]
步骤:
1. 在 Authentication 页面中，点击 Edit Password 或修改密码入口。
2. 输入当前密码。
3. 输入符合要求的新密码。
4. 确认保存。

预期:
1. 系统提示密码修改成功。
2. 用户使用新密码可以正常登录。
3. 旧密码失效，无法再用于登录。

### 当前密码输入错误 [边界]
步骤:
1. 在修改密码时，输入错误的当前密码。
2. 输入新密码并确认。

预期:
1. 系统提示当前密码不正确，拒绝修改。
2. 密码未发生变更。

### 新密码不符合安全规则 [边界]
步骤:
1. 输入正确的当前密码。
2. 输入过短、纯数字或无特殊字符的新密码。

预期:
1. 系统提示新密码不符合安全要求（例如：至少 8 位、需包含字母和数字等）。

### 两次输入新密码不一致 [边界]
步骤:
1. 输入正确当前密码。
2. 在 New Password 和 Confirm Password 中输入不同的值。

预期:
1. 系统提示两次输入不一致，拒绝保存。

### 未登录用户尝试修改密码 [负向]
步骤:
1. 未登录用户直接访问 /settings/authentication 页面。

预期:
1. 系统重定向到登录页面。

### 正确修改密码 [正向] （来自 case_prospector）
步骤:
1. 在 Authentication 页面，点击 "Edit Password" 按钮
2. 在弹出的表单中输入当前密码
3. 输入新密码并确认新密码
4. 点击保存

预期:
1. 密码编辑表单/弹窗出现
2. 当前密码验证通过
3. 新密码输入一致
4. 提示密码修改成功

### 使用弱密码 [边界]
步骤:
1. 在修改密码时输入简单密码如 "123456" 或短密码

预期:
1. 系统提示密码强度不足或要求最小长度

### 旧密码错误 [负向]
步骤:
1. 输入错误的当前密码
2. 输入新密码并保存

预期:
1. 系统提示当前密码错误，拒绝修改

### 新密码与确认密码不一致 [负向]
步骤:
1. 输入正确的当前密码
2. 新密码和确认密码输入不同内容

预期:
1. 系统提示两次输入不一致，拒绝保存

## 来源依据
- `docs/For_Users/settings.md#Authentication`: "Here you can change your current password."
- `依据通用经验`: 旧密码错误、新密码强度、重复输入不一致、未登录访问。
- `docs/For_Users/settings.md#Authentication`: "Click Edit Password to change your password"
- `依据实测观察`: Authentication 页面有 "Edit Password" 按钮

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 修改密码_正向 | for_users | 用户已登录，且当前处于 Settings 页面的 Authentication 板块。 用户已登录，位于 Settings ＞ Authentication 页面 | 1. 在 Authentication 页面中，点击 Edit Password 或修改密码入口。<br>2. 输入当前密码。<br>3. 输入符合要求的新密码。<br>4. 确认保存。<br>1. 在 Authentication 页面，点击 "Edit Password" 按钮<br>2. 在弹出的表单中输入当前密码<br>3. 输入新密码并确认新密码<br>4. 点击保存 | 1. 系统提示密码修改成功。<br>2. 用户使用新密码可以正常登录。<br>3. 旧密码失效，无法再用于登录。<br>1. 密码编辑表单/弹窗出现<br>2. 当前密码验证通过<br>3. 新密码输入一致<br>4. 提示密码修改成功 | `docs/For_Users/settings.md#Authentication`: "Here you can change your current password."<br>`docs/For_Users/settings.md#Authentication`: "Click Edit Password to change your password"<br>`依据通用经验`: 旧密码错误、新密码强度、重复输入不一致、未登录访问。 |
| 修改密码_反向 | for_users | 用户已登录，且当前处于 Settings 页面的 Authentication 板块。 用户已登录，位于 Settings ＞ Authentication 页面 | 1. 在修改密码时，输入错误的当前密码。<br>2. 输入新密码并确认。<br>1. 输入正确的当前密码。<br>2. 输入过短、纯数字或无特殊字符的新密码。<br>1. 输入正确当前密码。<br>2. 在 New Password 和 Confirm Password 中输入不同的值。<br>1. 未登录用户直接访问 /settings/authentication 页面。<br>1. 在修改密码时输入简单密码如 "123456" 或短密码<br>1. 输入错误的当前密码<br>2. 输入新密码并保存<br>1. 输入正确的当前密码<br>2. 新密码和确认密码输入不同内容 | 1. 系统提示当前密码不正确，拒绝修改。<br>2. 密码未发生变更。<br>1. 系统提示新密码不符合安全要求（例如：至少 8 位、需包含字母和数字等）。<br>1. 系统提示两次输入不一致，拒绝保存。<br>1. 系统重定向到登录页面。<br>1. 系统提示密码强度不足或要求最小长度<br>1. 系统提示当前密码错误，拒绝修改<br>1. 系统提示两次输入不一致，拒绝保存 | `docs/For_Users/settings.md#Authentication`: "Here you can change your current password."<br>`docs/For_Users/settings.md#Authentication`: "Click Edit Password to change your password"<br>`依据通用经验`: 旧密码错误、新密码强度、重复输入不一致、未登录访问。 |
