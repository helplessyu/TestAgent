# 修改显示名称
by: case_designer, case_prospector
功能点编码: fu-settings-name

## 关联功能
- 编码: fu-settings-name
- 模块: For Users
- 依赖前置功能点: fc-account-local-login

## 前置条件
用户已登录，且当前处于 Settings 页面的 Profile 板块。
用户已登录，位于 Settings > Profile 页面

## 用例列表

### 修改显示名称并保存 [正向]
步骤:
1. 在 Profile 页面中，找到 Name 输入框。
2. 修改当前显示名称（例如：从 "User1" 改为 "Alice"）。
3. 点击 Save 按钮。

预期:
1. 系统提示保存成功。
2. 顶部导航栏、卡片成员分配、评论等位置显示的新名称同步更新。

### 修改后未点击 Save [边界]
步骤:
1. 修改 Name 输入框内容。
2. 直接刷新页面。

预期:
1. 修改未保存，名称恢复为原值。

### 清空显示名称 [边界]
步骤:
1. 删除 Name 输入框中的全部内容。
2. 点击 Save。

预期:
1. 系统提示 Name 为必填项，或允许为空但显示用户名代替。

### 输入超长显示名称 [边界]
步骤:
1. 在 Name 输入框中输入超过 100 个字符的名称。
2. 点击 Save。

预期:
1. 系统限制输入长度或正常保存但显示截断。

### 未登录用户尝试修改 [负向]
步骤:
1. 未登录用户直接访问 /settings/profile 修改 Name。

预期:
1. 系统重定向到登录页面。

### 修改名称并保存 [正向]
步骤:
1. 在 Profile 页面，找到 "Name" 输入框
2. 清空原有内容，输入新名称
3. 点击 "Save" 按钮

预期:
1. 名称显示在输入框中
2. Save 按钮变为可用/点击成功
3. 页面提示保存成功，顶部用户名称同步更新

### 输入超长名称 [边界]
步骤:
1. 在 Name 输入框中输入超过 100 个字符

预期:
1. 系统可能限制输入长度或截断保存

### 输入空名称保存 [负向]
步骤:
1. 清空 Name 输入框
2. 点击 Save

预期:
1. 系统可能拒绝保存空名称，或恢复默认名称

## 来源依据
- `docs/For_Users/settings.md#Profile`: "In the profile settings you can add an avatar (from the disc), change your displayed name and add additional informations such as phone and organization name. Remember to click on the `Save` button!"
- `依据通用经验`: 未保存刷新、空值、超长输入、未登录访问。
- `docs/For_Users/settings.md#Profile`: "Change your displayed name in the Name field and click Save"
- `依据实测观察`: Profile 页面有 Name 输入框和 Save 按钮，修改后顶部用户名更新

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 修改显示名称_正向 | for_users | 用户已登录，且当前处于 Settings 页面的 Profile 板块。 用户已登录，位于 Settings ＞ Profile 页面 | 1. 在 Profile 页面中，找到 Name 输入框。<br>2. 修改当前显示名称（例如：从 "User1" 改为 "Alice"）。<br>3. 点击 Save 按钮。<br>1. 在 Profile 页面，找到 "Name" 输入框<br>2. 清空原有内容，输入新名称<br>3. 点击 "Save" 按钮 | 1. 系统提示保存成功。<br>2. 顶部导航栏、卡片成员分配、评论等位置显示的新名称同步更新。<br>1. 名称显示在输入框中<br>2. Save 按钮变为可用/点击成功<br>3. 页面提示保存成功，顶部用户名称同步更新 | `docs/For_Users/settings.md#Profile`: "In the profile settings you can add an avatar (from the disc), change your displayed name and add additional informations such as phone and organization name. Remember to click on the `Save` button!"<br>`docs/For_Users/settings.md#Profile`: "Change your displayed name in the Name field and click Save"<br>`依据通用经验`: 未保存刷新、空值、超长输入、未登录访问。 |
| 修改显示名称_反向 | for_users | 用户已登录，且当前处于 Settings 页面的 Profile 板块。 用户已登录，位于 Settings ＞ Profile 页面 | 1. 修改 Name 输入框内容。<br>2. 直接刷新页面。<br>1. 删除 Name 输入框中的全部内容。<br>2. 点击 Save。<br>1. 在 Name 输入框中输入超过 100 个字符的名称。<br>2. 点击 Save。<br>1. 未登录用户直接访问 /settings/profile 修改 Name。<br>1. 在 Name 输入框中输入超过 100 个字符<br>1. 清空 Name 输入框<br>2. 点击 Save | 1. 修改未保存，名称恢复为原值。<br>1. 系统提示 Name 为必填项，或允许为空但显示用户名代替。<br>1. 系统限制输入长度或正常保存但显示截断。<br>1. 系统重定向到登录页面。<br>1. 系统可能限制输入长度或截断保存<br>1. 系统可能拒绝保存空名称，或恢复默认名称 | `docs/For_Users/settings.md#Profile`: "In the profile settings you can add an avatar (from the disc), change your displayed name and add additional informations such as phone and organization name. Remember to click on the `Save` button!"<br>`docs/For_Users/settings.md#Profile`: "Change your displayed name in the Name field and click Save"<br>`依据通用经验`: 未保存刷新、空值、超长输入、未登录访问。 |
