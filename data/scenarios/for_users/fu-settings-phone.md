# 修改电话
by: case_designer, case_prospector
功能点编码: fu-settings-phone

## 关联功能
- 编码: fu-settings-phone
- 模块: For Users
- 依赖前置功能点: fc-account-local-login

## 前置条件
用户已登录，且当前处于 Settings 页面的 Profile 板块。
用户已登录，位于 Settings > Profile 页面

## 用例列表

### 修改电话并保存 [正向]
步骤:
1. 在 Profile 页面中，找到 Phone 输入框。
2. 输入有效的电话号码（例如：+1-555-1234）。
3. 点击 Save 按钮。

预期:
1. 系统提示保存成功。
2. 用户资料中的电话号码更新。

### 输入非数字字符 [边界]
步骤:
1. 在 Phone 输入框中输入包含字母或特殊符号的字符串。
2. 点击 Save。

预期:
1. 系统可能允许保存（电话格式多样化），或提示仅允许数字和特定符号。

### 输入超长电话号码 [边界]
步骤:
1. 输入超过 50 个字符的电话号码。

预期:
1. 系统限制输入长度或正常保存。

### 清空电话号码 [边界]
步骤:
1. 删除 Phone 输入框中的全部内容后点击 Save。

预期:
1. 系统允许保存为空（通常电话为可选字段）。

### 未登录用户尝试修改 [负向]
步骤:
1. 未登录用户直接访问 /settings/profile 修改 Phone。

预期:
1. 系统重定向到登录页面。

### 输入电话号码并保存 [正向]
步骤:
1. 在 Profile 页面，找到 "Phone" 输入框
2. 输入电话号码
3. 点击 "Save" 按钮

预期:
1. 电话号码显示在输入框中
2. 保存成功

### 输入非数字字符 [边界] （来自 case_prospector）
步骤:
1. 在 Phone 输入框中输入包含字母或特殊符号的内容

预期:
1. 系统可能允许输入（自由格式电话）或过滤非数字字符（观察实际行为）

### 输入无效格式电话 [负向]
步骤:
1. 输入明显无效的电话格式如 "abc-def-ghij"
2. 点击 Save

预期:
1. 系统可能拒绝或给出格式错误提示（观察实际行为）

## 来源依据
- `docs/For_Users/settings.md#Profile`: In the profile settings you can add an avatar (from the disc), change your displayed name and add additional informations such as phone and organization name. Remember to click on the `Save` button!
- `依据通用经验`: 格式校验、超长、空值、未登录访问。
- `docs/For_Users/settings.md#Profile`: "Add your phone number in the Phone field and click Save"
- `依据实测观察`: Profile 页面有 Phone 输入框

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 修改电话_正向 | for_users | 用户已登录，且当前处于 Settings 页面的 Profile 板块。 用户已登录，位于 Settings ＞ Profile 页面 | 1. 在 Profile 页面中，找到 Phone 输入框。<br>2. 输入有效的电话号码（例如：+1-555-1234）。<br>3. 点击 Save 按钮。<br>1. 在 Profile 页面，找到 "Phone" 输入框<br>2. 输入电话号码<br>3. 点击 "Save" 按钮 | 1. 系统提示保存成功。<br>2. 用户资料中的电话号码更新。<br>1. 电话号码显示在输入框中<br>2. 保存成功 | `docs/For_Users/settings.md#Profile`: In the profile settings you can add an avatar (from the disc), change your displayed name and add additional informations such as phone and organization name. Remember to click on the `Save` button!<br>`docs/For_Users/settings.md#Profile`: "Add your phone number in the Phone field and click Save"<br>`依据通用经验`: 格式校验、超长、空值、未登录访问。 |
| 修改电话_反向 | for_users | 用户已登录，且当前处于 Settings 页面的 Profile 板块。 用户已登录，位于 Settings ＞ Profile 页面 | 1. 在 Phone 输入框中输入包含字母或特殊符号的字符串。<br>2. 点击 Save。<br>1. 输入超过 50 个字符的电话号码。<br>1. 删除 Phone 输入框中的全部内容后点击 Save。<br>1. 未登录用户直接访问 /settings/profile 修改 Phone。<br>1. 在 Phone 输入框中输入包含字母或特殊符号的内容<br>1. 输入明显无效的电话格式如 "abc-def-ghij"<br>2. 点击 Save | 1. 系统可能允许保存（电话格式多样化），或提示仅允许数字和特定符号。<br>1. 系统限制输入长度或正常保存。<br>1. 系统允许保存为空（通常电话为可选字段）。<br>1. 系统重定向到登录页面。<br>1. 系统可能允许输入（自由格式电话）或过滤非数字字符（观察实际行为）<br>1. 系统可能拒绝或给出格式错误提示（观察实际行为） | `docs/For_Users/settings.md#Profile`: In the profile settings you can add an avatar (from the disc), change your displayed name and add additional informations such as phone and organization name. Remember to click on the `Save` button!<br>`docs/For_Users/settings.md#Profile`: "Add your phone number in the Phone field and click Save"<br>`依据通用经验`: 格式校验、超长、空值、未登录访问。 |
