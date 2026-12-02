# 修改组织名称
by: case_designer, case_prospector
功能点编码: fu-settings-org

## 关联功能
- 编码: fu-settings-org
- 模块: For Users
- 依赖前置功能点: fc-account-local-login

## 前置条件
用户已登录，且当前处于 Settings 页面的 Profile 板块。
用户已登录，位于 Settings > Profile 页面

## 用例列表

### 修改组织名称并保存 [正向]
步骤:
1. 在 Profile 页面中，找到 Organization 输入框。
2. 输入或修改组织名称（例如："MyCompany Inc."）。
3. 点击 Save 按钮。

预期:
1. 系统提示保存成功。
2. 用户资料中的组织名称更新。

### 清空组织名称 [边界]
步骤:
1. 删除 Organization 输入框中的全部内容。
2. 点击 Save。

预期:
1. 系统允许保存为空（因 Organization 通常为可选字段），或恢复默认值。

### 输入超长组织名称 [边界]
步骤:
1. 在 Organization 输入框中输入超过 200 个字符的内容。
2. 点击 Save。

预期:
1. 系统限制输入长度或正常保存。

### 未登录用户尝试修改 [负向]
步骤:
1. 未登录用户直接访问 /settings/profile 修改 Organization。

预期:
1. 系统重定向到登录页面。

### 修改组织名称并保存 [正向] （来自 case_prospector）
步骤:
1. 在 Profile 页面，找到 "Organization" 输入框
2. 输入组织名称
3. 点击 "Save" 按钮

预期:
1. 组织名称显示在输入框中
2. 保存成功

### 输入超长组织名称 [边界] （来自 case_prospector）
步骤:
1. 在 Organization 输入框中输入超过 200 个字符

预期:
1. 系统可能限制输入长度

## 来源依据
- `docs/For_Users/settings.md#Profile`: "In the profile settings you can add an avatar (from the disc), change your displayed name and add additional informations such as phone and organization name. Remember to click on the `Save` button!"
- `依据通用经验`: 空值可选、超长输入、未登录访问。
- `docs/For_Users/settings.md#Profile`: "Add or change the organization name in the Organization field and click Save"
- `依据实测观察`: Profile 页面有 Organization 输入框

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 修改组织名称_正向 | for_users | 用户已登录，且当前处于 Settings 页面的 Profile 板块。 用户已登录，位于 Settings ＞ Profile 页面 | 1. 在 Profile 页面中，找到 Organization 输入框。<br>2. 输入或修改组织名称（例如："MyCompany Inc."）。<br>3. 点击 Save 按钮。<br>1. 在 Profile 页面，找到 "Organization" 输入框<br>2. 输入组织名称<br>3. 点击 "Save" 按钮 | 1. 系统提示保存成功。<br>2. 用户资料中的组织名称更新。<br>1. 组织名称显示在输入框中<br>2. 保存成功 | `docs/For_Users/settings.md#Profile`: "In the profile settings you can add an avatar (from the disc), change your displayed name and add additional informations such as phone and organization name. Remember to click on the `Save` button!"<br>`docs/For_Users/settings.md#Profile`: "Add or change the organization name in the Organization field and click Save"<br>`依据通用经验`: 空值可选、超长输入、未登录访问。 |
| 修改组织名称_反向 | for_users | 用户已登录，且当前处于 Settings 页面的 Profile 板块。 用户已登录，位于 Settings ＞ Profile 页面 | 1. 删除 Organization 输入框中的全部内容。<br>2. 点击 Save。<br>1. 在 Organization 输入框中输入超过 200 个字符的内容。<br>2. 点击 Save。<br>1. 未登录用户直接访问 /settings/profile 修改 Organization。<br>1. 在 Organization 输入框中输入超过 200 个字符 | 1. 系统允许保存为空（因 Organization 通常为可选字段），或恢复默认值。<br>1. 系统限制输入长度或正常保存。<br>1. 系统重定向到登录页面。<br>1. 系统可能限制输入长度 | `docs/For_Users/settings.md#Profile`: "In the profile settings you can add an avatar (from the disc), change your displayed name and add additional informations such as phone and organization name. Remember to click on the `Save` button!"<br>`docs/For_Users/settings.md#Profile`: "Add or change the organization name in the Organization field and click Save"<br>`依据通用经验`: 空值可选、超长输入、未登录访问。 |
