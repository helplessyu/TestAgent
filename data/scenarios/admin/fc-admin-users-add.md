# 添加用户（管理员）
by: case_designer, case_prospector
功能点编码: fc-admin-users-add

## 关联功能
- 编码: fc-admin-users-add
- 模块: 实例管理
- 依赖前置功能点: fc-admin-users-list

## 前置条件
1. 当前用户已以管理员身份登录系统。
2. 已成功导航至 "Settings: Users" 页面（/settings/users）。
3. 用户列表已正常加载。
管理员已登录并进入 /settings/users 页面。

## 用例列表

### 填写必填字段完成添加 [正向]
步骤:
1. 在用户列表页面点击 "Add User" 按钮。
2. 在弹出的 "Add User" 对话框中，仅填写 Email、Password、Name 三个必填字段。
3. 保持 Username 字段为空。
4. 点击 "Add User" 按钮提交。

预期:
1. 对话框正常弹出，包含 Email、Password（带 Toggle password visibility）、Name、Username (optional) 输入框。
2. 提交后对话框关闭，无错误提示。
3. 用户列表自动刷新，新创建的用户出现在列表中。
4. 新用户行的 Admin 字段默认显示为管理员，Email Verification 字段为空。

### 填写全部字段完成添加 [正向]
步骤:
1. 点击 "Add User" 按钮。
2. 在对话框中填写 Email、Password、Name，并在 Username (optional) 中输入自定义用户名。
3. 点击 "Add User" 按钮提交。

预期:
1. 对话框正常关闭，列表刷新后新用户显示已填写的 Username。
2. 新用户各项信息与输入值一致。

### 添加重复邮箱用户 [负向]
步骤:
1. 点击 "Add User" 按钮。
2. 在 Email 字段中输入一个已存在于系统中的邮箱地址。
3. 填写其余必填字段并提交。

预期:
1. 系统阻止提交，显示错误提示，指明该邮箱已注册。
2. 对话框保持打开状态，已填写内容保留（除密码外）。
3. 列表中未新增重复用户。

### 必填字段为空提交 [负向]
步骤:
1. 点击 "Add User" 按钮。
2. 将 Email、Password、Name 全部留空或部分留空。
3. 点击 "Add User" 提交。

预期:
1. 系统对空值字段给出即时验证错误或提交后统一提示。
2. 提交未生效，对话框不关闭，列表无变化。

### 邮箱格式无效 [边界]
步骤:
1. 点击 "Add User" 按钮。
2. 在 Email 字段输入不符合标准邮箱格式的字符串（如 "test@@example" 或 "not-an-email"）。
3. 填写其他必填字段并提交。

预期:
1. 系统校验邮箱格式并阻止提交，给出格式错误提示。
2. 用户未被创建。

### 密码过短或仅含空格 [边界]
步骤:
1. 点击 "Add User" 按钮。
2. 在 Password 字段输入少于系统最小长度要求的密码，或仅输入空格。
3. 填写其余必填字段并提交。

预期:
1. 系统提示密码不符合安全策略要求（如长度不足）。
2. 提交未通过，用户未创建。

### 填写全部必填字段并提交 [正向]
步骤:
1. 点击页面顶部右侧的 "Add User" 按钮。
2. 在弹出的 "Add User" 对话框中填写 Email、Password、Name。
3. 点击 "Add User" 提交按钮。

预期:
1. "Add User" 对话框弹出，包含 Email、Password（带 Toggle password visibility 图标）、Name、Username (optional) 输入框。
2. 提交后对话框关闭。
3. 用户列表实时刷新，新创建的用户出现在列表中。
4. 新用户默认 Admin 权限为开启状态，Email Verification 状态为空。

### 仅填写必填字段提交 [替代]
步骤:
1. 点击 "Add User" 按钮打开对话框。
2. 仅填写 Email、Password、Name 三个必填字段，Username 字段留空。
3. 点击 "Add User" 提交。

预期:
1. 提交成功，对话框关闭。
2. 列表中新增用户行的 Username 列显示为空或占位符。

### 用户名称为空 [边界]
步骤:
1. 点击 "Add User" 按钮打开对话框。
2. Email 和 Password 填写有效值，Name 字段留空。
3. 点击 "Add User" 提交。

预期:
1. 提交按钮点击后无响应或表单校验阻止提交，Name 字段显示红色边框或提示信息。

### 使用已存在的邮箱地址 [负向]
步骤:
1. 点击 "Add User" 按钮打开对话框。
2. Email 字段填写列表中已存在的用户邮箱。
3. Password 和 Name 填写有效值。
4. 点击 "Add User" 提交。

预期:
1. 提交失败，对话框保持打开状态。
2. Email 字段显示错误提示，提示该邮箱已被注册。

### 使用无效邮箱格式 [负向]
步骤:
1. 点击 "Add User" 按钮打开对话框。
2. Email 字段填写不包含 @ 符号或域名不完整的字符串（如 "test"）。
3. Password 和 Name 填写有效值。
4. 点击 "Add User" 提交。

预期:
1. 提交按钮点击后无响应或表单校验阻止提交，Email 字段显示格式错误提示。

### 使用超短密码 [边界]
步骤:
1. 点击 "Add User" 按钮打开对话框。
2. Email 和 Name 填写有效值，Password 字段填写少于 6 位字符（如 "123"）。
3. 点击 "Add User" 提交。

预期:
1. 提交按钮点击后无响应或表单校验阻止提交，Password 字段显示密码长度不足提示。

### 点击对话框外区域取消 [负向]
步骤:
1. 点击 "Add User" 按钮打开对话框。
2. 点击对话框背景遮罩区域。

预期:
1. 对话框关闭，无新用户被创建，列表保持不变。

## 来源依据
- `依据通用经验`: 管理员添加用户场景基于通用后台用户管理设计模式补充。KG 中未提供具体文档来源，docs/For_Users/settings.md 未覆盖实例管理功能。
- `依据通用经验`: 邮箱唯一性、必填校验、格式校验属于表单通用异常规则。
- `依据实测观察`: 在 /settings/users 页面实测发现，Add User 对话框包含 Email、Password（带 Toggle password visibility）、Name、Username (optional) 输入框。提交后列表实时刷新，新用户默认 Admin 权限且 Email Verification 为空。

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 添加用户（管理员）_正向 | admin | 1. 当前用户已以管理员身份登录系统。 2. 已成功导航至 "Settings: Users" 页面（/settings/users）。 3. 用户列表已正常加载。 管理员已登录并进入 /settings/users 页面。 | 1. 在用户列表页面点击 "Add User" 按钮。<br>2. 在弹出的 "Add User" 对话框中，仅填写 Email、Password、Name 三个必填字段。<br>3. 保持 Username 字段为空。<br>4. 点击 "Add User" 按钮提交。<br>1. 点击 "Add User" 按钮。<br>2. 在对话框中填写 Email、Password、Name，并在 Username (optional) 中输入自定义用户名。<br>3. 点击 "Add User" 按钮提交。<br>1. 点击页面顶部右侧的 "Add User" 按钮。<br>2. 在弹出的 "Add User" 对话框中填写 Email、Password、Name。<br>3. 点击 "Add User" 提交按钮。<br>1. 点击 "Add User" 按钮打开对话框。<br>2. 仅填写 Email、Password、Name 三个必填字段，Username 字段留空。<br>3. 点击 "Add User" 提交。 | 1. 对话框正常弹出，包含 Email、Password（带 Toggle password visibility）、Name、Username (optional) 输入框。<br>2. 提交后对话框关闭，无错误提示。<br>3. 用户列表自动刷新，新创建的用户出现在列表中。<br>4. 新用户行的 Admin 字段默认显示为管理员，Email Verification 字段为空。<br>1. 对话框正常关闭，列表刷新后新用户显示已填写的 Username。<br>2. 新用户各项信息与输入值一致。<br>1. "Add User" 对话框弹出，包含 Email、Password（带 Toggle password visibility 图标）、Name、Username (optional) 输入框。<br>2. 提交后对话框关闭。<br>3. 用户列表实时刷新，新创建的用户出现在列表中。<br>4. 新用户默认 Admin 权限为开启状态，Email Verification 状态为空。<br>1. 提交成功，对话框关闭。<br>2. 列表中新增用户行的 Username 列显示为空或占位符。 | `依据通用经验`: 管理员添加用户场景基于通用后台用户管理设计模式补充。KG 中未提供具体文档来源，docs/For_Users/settings.md 未覆盖实例管理功能。<br>`依据通用经验`: 管理员添加用户场景基于通用后台用户管理设计模式补充。KG 中未提供具体文档来源，docs/For_Users/settings.md 未覆盖实例管理功能。<br>`依据通用经验`: 邮箱唯一性、必填校验、格式校验属于表单通用异常规则。 |
| 添加用户（管理员）_反向 | admin | 1. 当前用户已以管理员身份登录系统。 2. 已成功导航至 "Settings: Users" 页面（/settings/users）。 3. 用户列表已正常加载。 管理员已登录并进入 /settings/users 页面。 | 1. 点击 "Add User" 按钮。<br>2. 在 Email 字段中输入一个已存在于系统中的邮箱地址。<br>3. 填写其余必填字段并提交。<br>1. 点击 "Add User" 按钮。<br>2. 将 Email、Password、Name 全部留空或部分留空。<br>3. 点击 "Add User" 提交。<br>1. 点击 "Add User" 按钮。<br>2. 在 Email 字段输入不符合标准邮箱格式的字符串（如 "test@@example" 或 "not-an-email"）。<br>3. 填写其他必填字段并提交。<br>1. 点击 "Add User" 按钮。<br>2. 在 Password 字段输入少于系统最小长度要求的密码，或仅输入空格。<br>3. 填写其余必填字段并提交。<br>1. 点击 "Add User" 按钮打开对话框。<br>2. Email 和 Password 填写有效值，Name 字段留空。<br>3. 点击 "Add User" 提交。<br>1. 点击 "Add User" 按钮打开对话框。<br>2. Email 字段填写列表中已存在的用户邮箱。<br>3. Password 和 Name 填写有效值。<br>4. 点击 "Add User" 提交。<br>1. 点击 "Add User" 按钮打开对话框。<br>2. Email 字段填写不包含 @ 符号或域名不完整的字符串（如 "test"）。<br>3. Password 和 Name 填写有效值。<br>4. 点击 "Add User" 提交。<br>1. 点击 "Add User" 按钮打开对话框。<br>2. Email 和 Name 填写有效值，Password 字段填写少于 6 位字符（如 "123"）。<br>3. 点击 "Add User" 提交。<br>1. 点击 "Add User" 按钮打开对话框。<br>2. 点击对话框背景遮罩区域。 | 1. 系统阻止提交，显示错误提示，指明该邮箱已注册。<br>2. 对话框保持打开状态，已填写内容保留（除密码外）。<br>3. 列表中未新增重复用户。<br>1. 系统对空值字段给出即时验证错误或提交后统一提示。<br>2. 提交未生效，对话框不关闭，列表无变化。<br>1. 系统校验邮箱格式并阻止提交，给出格式错误提示。<br>2. 用户未被创建。<br>1. 系统提示密码不符合安全策略要求（如长度不足）。<br>2. 提交未通过，用户未创建。<br>1. 提交按钮点击后无响应或表单校验阻止提交，Name 字段显示红色边框或提示信息。<br>1. 提交失败，对话框保持打开状态。<br>2. Email 字段显示错误提示，提示该邮箱已被注册。<br>1. 提交按钮点击后无响应或表单校验阻止提交，Email 字段显示格式错误提示。<br>1. 提交按钮点击后无响应或表单校验阻止提交，Password 字段显示密码长度不足提示。<br>1. 对话框关闭，无新用户被创建，列表保持不变。 | `依据通用经验`: 管理员添加用户场景基于通用后台用户管理设计模式补充。KG 中未提供具体文档来源，docs/For_Users/settings.md 未覆盖实例管理功能。<br>`依据通用经验`: 管理员添加用户场景基于通用后台用户管理设计模式补充。KG 中未提供具体文档来源，docs/For_Users/settings.md 未覆盖实例管理功能。<br>`依据通用经验`: 邮箱唯一性、必填校验、格式校验属于表单通用异常规则。 |
