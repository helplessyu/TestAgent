# 编辑特定用户信息
by: case_designer, case_prospector
功能点编码: fc-admin-users-edit

## 关联功能
- 编码: fc-admin-users-edit
- 模块: 实例管理
- 依赖前置功能点: fc-admin-users-list

## 前置条件
1. 当前用户已以管理员身份登录系统。
2. 已成功导航至 "Settings: Users" 页面（/settings/users）。
3. 用户列表中至少存在一个可编辑的目标用户。
管理员已登录并进入 /settings/users 页面，页面中至少存在一个可编辑的用户。

## 用例列表

### 编辑用户名称并保存 [正向]
步骤:
1. 在用户列表中定位目标用户行。
2. 点击该用户行右侧的 "Edit User" 按钮。
3. 在弹出的操作菜单中选择 "Edit Information"。
4. 修改 Name 字段为新的合法值。
5. 点击 "Save" 保存。

预期:
1. 操作菜单正确弹出，包含 Edit Information、Edit Username、Edit Email、Edit Password、Check Activity、Check User Account Activity、Delete User 选项。
2. 进入编辑界面后 Name 字段预填充原值。
3. 保存后对话框关闭，系统提示保存成功（或以列表刷新为成功标志）。
4. 用户列表中该用户的 Name 列实时更新为新值。

### 编辑用户邮箱并保存 [替代]
步骤:
1. 在用户行点击 "Edit User"，选择 "Edit Email"。
2. 输入新的合法且未重复的邮箱地址。
3. 点击保存。

预期:
1. 保存后该用户 Email 列更新为新地址。
2. 若新邮箱需要验证，Email Verification 字段变为未验证状态或保持原状态（需按系统设计）。

### 编辑用户密码 [替代]
步骤:
1. 在用户行点击 "Edit User"，选择 "Edit Password"。
2. 输入符合安全策略的新密码并确认。
3. 点击保存。

预期:
1. 密码修改成功提示出现，用户下次登录需使用新密码。
2. 列表中无密码明文展示，仅操作完成提示。

### 取消编辑操作 [边界]
步骤:
1. 点击 "Edit User" 并选择 "Edit Information"。
2. 修改 Name 字段。
3. 点击 "Cancel" 或直接关闭对话框。

预期:
1. 对话框关闭，用户列表中该用户名称保持原值，未发生变更。

### 修改为已存在邮箱 [负向]
步骤:
1. 选择 "Edit Email"。
2. 输入另一个已注册用户的邮箱地址。
3. 点击保存。

预期:
1. 系统阻止保存，提示邮箱地址已被占用。
2. 该用户的邮箱未变更。

### 清空必填字段后保存 [负向]
步骤:
1. 进入 "Edit Information" 或 "Edit Username"。
2. 将 Name 或 Username 字段清空。
3. 点击保存。

预期:
1. 系统校验并提示必填项不能为空，保存未生效。

### 修改用户 Name 并保存 [正向]
步骤:
1. 在目标用户行点击 "Edit User" 按钮。
2. 在弹出的操作菜单中选择 "Edit Information"。
3. 在弹出的对话框中修改 Name 字段的值。
4. 点击 "Save" 按钮保存。

预期:
1. 点击 "Edit User" 后弹出操作菜单，包含：Edit Information、Edit Username、Edit Email、Edit Password、Check Activity、Check User Account Activity、Delete User。
2. "Edit Information" 对话框弹出，包含 Name、Username 可编辑字段，以及 Email、Is Admin 只读字段。
3. 修改 Name 后，Save 按钮由 disabled 状态变为 enabled 状态。
4. 点击 Save 后对话框关闭，列表中该用户的 Name 列更新为修改后的值。

### 通过 Edit Username 修改用户名 [替代]
步骤:
1. 在目标用户行点击 "Edit User" 按钮。
2. 在弹出的操作菜单中选择 "Edit Username"。
3. 在弹出的对话框中修改 Username 字段的值。
4. 点击 "Save" 按钮保存。

预期:
1. "Edit Username" 对话框弹出，包含 Username 输入框。
2. 修改 Username 后点击 Save，对话框关闭。
3. 列表中该用户的 Username 列更新为修改后的值。

### 通过 Edit Email 修改邮箱 [替代]
步骤:
1. 在目标用户行点击 "Edit User" 按钮。
2. 在弹出的操作菜单中选择 "Edit Email"。
3. 在弹出的对话框中修改 Email 字段的值。
4. 点击 "Save" 按钮保存。

预期:
1. "Edit Email" 对话框弹出，包含 Email 输入框。
2. 修改 Email 后点击 Save，对话框关闭。
3. 列表中该用户的 Email 列更新为修改后的值。

### 通过 Edit Password 修改密码 [替代]
步骤:
1. 在目标用户行点击 "Edit User" 按钮。
2. 在弹出的操作菜单中选择 "Edit Password"。
3. 在弹出的对话框中填写新密码。
4. 点击 "Save" 按钮保存。

预期:
1. "Edit Password" 对话框弹出，包含 Password 输入框（带 Toggle password visibility 图标）。
2. 填写新密码后点击 Save，对话框关闭。
3. 用户可使用新密码重新登录。

### 保存时 Name 为空 [边界]
步骤:
1. 在目标用户行点击 "Edit User" 按钮。
2. 选择 "Edit Information"。
3. 将 Name 字段清空。
4. 点击 "Save" 按钮。

预期:
1. 提交被阻止，Name 字段显示红色边框或必填提示。
2. 对话框保持打开状态，无数据被保存。

### 保存时 Email 格式错误 [负向]
步骤:
1. 在目标用户行点击 "Edit User" 按钮。
2. 选择 "Edit Email"。
3. 在 Email 字段填写无效格式（如 "not-an-email"）。
4. 点击 "Save" 按钮。

预期:
1. 提交被阻止，Email 字段显示格式错误提示。
2. 对话框保持打开状态，无数据被保存。

### 点击 Cancel 取消编辑 [负向]
步骤:
1. 在目标用户行点击 "Edit User" 按钮。
2. 选择 "Edit Information"。
3. 修改 Name 字段的值。
4. 点击 "Cancel" 按钮。

预期:
1. 对话框关闭。
2. 列表中该用户的 Name 列保持原值，未发生变化。

## 来源依据
- `依据通用经验`: 管理员编辑用户信息场景基于通用后台用户管理设计模式补充。KG 中未提供具体文档来源，docs/For_Users/settings.md 未覆盖实例管理功能。
- `依据通用经验`: 邮箱唯一性约束、必填校验为通用表单规则。
- `依据实测观察`: 在 /settings/users 页面实测发现，点击 Edit User 弹出操作菜单包含 7 项：Edit Information、Edit Username、Edit Email、Edit Password、Check Activity、Check User Account Activity、Delete User。Edit Information 对话框包含 Name、Username 可编辑字段与 Email、Is Admin 只读字段，修改 Name 后 Save 按钮由 disabled 变为 enabled。

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 编辑特定用户信息_正向 | admin | 1. 当前用户已以管理员身份登录系统。 2. 已成功导航至 "Settings: Users" 页面（/settings/users）。 3. 用户列表中至少存在一个可编辑的目标用户。 管理员已登录并进入 /settings/users 页面，页面中至少存在一个可编辑的用户。 | 1. 在用户列表中定位目标用户行。<br>2. 点击该用户行右侧的 "Edit User" 按钮。<br>3. 在弹出的操作菜单中选择 "Edit Information"。<br>4. 修改 Name 字段为新的合法值。<br>5. 点击 "Save" 保存。<br>1. 在用户行点击 "Edit User"，选择 "Edit Email"。<br>2. 输入新的合法且未重复的邮箱地址。<br>3. 点击保存。<br>1. 在用户行点击 "Edit User"，选择 "Edit Password"。<br>2. 输入符合安全策略的新密码并确认。<br>3. 点击保存。<br>1. 在目标用户行点击 "Edit User" 按钮。<br>2. 在弹出的操作菜单中选择 "Edit Information"。<br>3. 在弹出的对话框中修改 Name 字段的值。<br>4. 点击 "Save" 按钮保存。<br>1. 在目标用户行点击 "Edit User" 按钮。<br>2. 在弹出的操作菜单中选择 "Edit Username"。<br>3. 在弹出的对话框中修改 Username 字段的值。<br>4. 点击 "Save" 按钮保存。<br>1. 在目标用户行点击 "Edit User" 按钮。<br>2. 在弹出的操作菜单中选择 "Edit Email"。<br>3. 在弹出的对话框中修改 Email 字段的值。<br>4. 点击 "Save" 按钮保存。<br>1. 在目标用户行点击 "Edit User" 按钮。<br>2. 在弹出的操作菜单中选择 "Edit Password"。<br>3. 在弹出的对话框中填写新密码。<br>4. 点击 "Save" 按钮保存。 | 1. 操作菜单正确弹出，包含 Edit Information、Edit Username、Edit Email、Edit Password、Check Activity、Check User Account Activity、Delete User 选项。<br>2. 进入编辑界面后 Name 字段预填充原值。<br>3. 保存后对话框关闭，系统提示保存成功（或以列表刷新为成功标志）。<br>4. 用户列表中该用户的 Name 列实时更新为新值。<br>1. 保存后该用户 Email 列更新为新地址。<br>2. 若新邮箱需要验证，Email Verification 字段变为未验证状态或保持原状态（需按系统设计）。<br>1. 密码修改成功提示出现，用户下次登录需使用新密码。<br>2. 列表中无密码明文展示，仅操作完成提示。<br>1. 点击 "Edit User" 后弹出操作菜单，包含：Edit Information、Edit Username、Edit Email、Edit Password、Check Activity、Check User Account Activity、Delete User。<br>2. "Edit Information" 对话框弹出，包含 Name、Username 可编辑字段，以及 Email、Is Admin 只读字段。<br>3. 修改 Name 后，Save 按钮由 disabled 状态变为 enabled 状态。<br>4. 点击 Save 后对话框关闭，列表中该用户的 Name 列更新为修改后的值。<br>1. "Edit Username" 对话框弹出，包含 Username 输入框。<br>2. 修改 Username 后点击 Save，对话框关闭。<br>3. 列表中该用户的 Username 列更新为修改后的值。<br>1. "Edit Email" 对话框弹出，包含 Email 输入框。<br>2. 修改 Email 后点击 Save，对话框关闭。<br>3. 列表中该用户的 Email 列更新为修改后的值。<br>1. "Edit Password" 对话框弹出，包含 Password 输入框（带 Toggle password visibility 图标）。<br>2. 填写新密码后点击 Save，对话框关闭。<br>3. 用户可使用新密码重新登录。 | `依据通用经验`: 管理员编辑用户信息场景基于通用后台用户管理设计模式补充。KG 中未提供具体文档来源，docs/For_Users/settings.md 未覆盖实例管理功能。<br>`依据通用经验`: 管理员编辑用户信息场景基于通用后台用户管理设计模式补充。KG 中未提供具体文档来源，docs/For_Users/settings.md 未覆盖实例管理功能。<br>`依据通用经验`: 邮箱唯一性约束、必填校验为通用表单规则。 |
| 编辑特定用户信息_反向 | admin | 1. 当前用户已以管理员身份登录系统。 2. 已成功导航至 "Settings: Users" 页面（/settings/users）。 3. 用户列表中至少存在一个可编辑的目标用户。 管理员已登录并进入 /settings/users 页面，页面中至少存在一个可编辑的用户。 | 1. 点击 "Edit User" 并选择 "Edit Information"。<br>2. 修改 Name 字段。<br>3. 点击 "Cancel" 或直接关闭对话框。<br>1. 选择 "Edit Email"。<br>2. 输入另一个已注册用户的邮箱地址。<br>3. 点击保存。<br>1. 进入 "Edit Information" 或 "Edit Username"。<br>2. 将 Name 或 Username 字段清空。<br>3. 点击保存。<br>1. 在目标用户行点击 "Edit User" 按钮。<br>2. 选择 "Edit Information"。<br>3. 将 Name 字段清空。<br>4. 点击 "Save" 按钮。<br>1. 在目标用户行点击 "Edit User" 按钮。<br>2. 选择 "Edit Email"。<br>3. 在 Email 字段填写无效格式（如 "not-an-email"）。<br>4. 点击 "Save" 按钮。<br>1. 在目标用户行点击 "Edit User" 按钮。<br>2. 选择 "Edit Information"。<br>3. 修改 Name 字段的值。<br>4. 点击 "Cancel" 按钮。 | 1. 对话框关闭，用户列表中该用户名称保持原值，未发生变更。<br>1. 系统阻止保存，提示邮箱地址已被占用。<br>2. 该用户的邮箱未变更。<br>1. 系统校验并提示必填项不能为空，保存未生效。<br>1. 提交被阻止，Name 字段显示红色边框或必填提示。<br>2. 对话框保持打开状态，无数据被保存。<br>1. 提交被阻止，Email 字段显示格式错误提示。<br>2. 对话框保持打开状态，无数据被保存。<br>1. 对话框关闭。<br>2. 列表中该用户的 Name 列保持原值，未发生变化。 | `依据通用经验`: 管理员编辑用户信息场景基于通用后台用户管理设计模式补充。KG 中未提供具体文档来源，docs/For_Users/settings.md 未覆盖实例管理功能。<br>`依据通用经验`: 管理员编辑用户信息场景基于通用后台用户管理设计模式补充。KG 中未提供具体文档来源，docs/For_Users/settings.md 未覆盖实例管理功能。<br>`依据通用经验`: 邮箱唯一性约束、必填校验为通用表单规则。 |
