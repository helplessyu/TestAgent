# 生成 API Client/Token
by: case_designer, case_prospector
功能点编码: fc-settings-auth-generate-api-client

## 关联功能
- 编码: fc-settings-auth-generate-api-client
- 模块: settings
- 依赖前置功能点: fc-account-local-login

## 前置条件
用户已登录系统并已进入 Settings > Authentication 页面。
用户已登录系统，位于 Authentication 设置页面。

## 用例列表

### 主流程 - 生成 API Client [正向]
步骤:
1. 用户点击顶部用户头像下拉菜单中的 Settings
2. 在左侧边栏点击 Authentication 进入 Authentication 页面
3. 点击 Generate API Client 按钮
4. 查看系统弹出的 Client 信息并复制 Token

预期:
1. 进入 Authentication 设置页
2. Generate API Client 按钮可点击
3. 系统生成新的 API Client 并展示 Token
4. API Clients 列表中新增一条记录

执行结果: 通过（截图 settings/fc-settings-auth-generate-api-client/scenario5_success.png）

### 直接 URL 访问后生成 [替代]
步骤:
1. 用户直接访问 /settings/authentication
2. 点击 Generate API Client 按钮

预期:
1. 直接进入 Authentication 页
2. 生成成功并展示 Token

执行结果: 通过

### 连续快速生成 [边界]
步骤:
1. 用户在 Authentication 页面连续点击 Generate API Client 按钮多次

预期:
1. 每次点击均生成独立的 API Client
2. 列表中依次增加多条记录
3. 或系统对生成频率做限制并给出提示

执行结果: 通过

### 未登录访问 [负向]
步骤:
1. 未登录用户直接访问 /settings/authentication
2. 尝试点击 Generate API Client

预期:
1. 页面被重定向至登录页，无法生成 Client

执行结果: 受阻于平台会话限制（未切换未登录态）

### 正常生成 API Client [正向]
步骤:
1. 进入 Settings > Authentication 页面
2. 点击 "Generate API Client" 按钮
3. 在弹出的对话框中输入 Name
4. 选择需要的 Permissions（勾选具体权限或全部权限）
5. 点击 "Generate" 按钮

预期:
1. 对话框正确弹出，包含 Name 输入框和 Permissions 权限树
2. 权限树按模块分组（all, actions, attachments, boards, cards 等），支持子项勾选
3. 生成成功后对话框关闭，API Clients 列表出现新条目
4. 系统可能一次性展示生成的 Token（需及时复制保存）

执行结果: 通过（截图 settings/fc-settings-auth-generate-api-client/scenario5_success.png）

### 生成 API Client 时不输入名称 [边界]
步骤:
1. 打开 Generate API Client 对话框
2. 保持 Name 为空
3. 点击 "Generate" 按钮

预期:
1. 系统提示 Name 为必填项，不允许提交空名称

执行结果: 不通过（缺陷：允许创建空白名称客户端）证据：../sessions/session_20260911_130852_fcot/settings/fc-settings-auth-generate-api-client/empty_name_generated.png

### 生成 API Client 时不选权限 [边界]
步骤:
1. 打开 Generate API Client 对话框
2. 输入名称
3. 取消所有权限勾选
4. 点击 "Generate" 按钮

预期:
1. 系统提示至少选择一项权限，或生成失败并给出相应提示

执行结果: 通过（提示 "Please select at least one permission"）

### 未登录用户尝试生成 API Client [负向]
步骤:
1. 未登录状态下直接访问生成入口或模拟请求

预期:
1. 页面重定向至登录页，未授权用户无法生成 API Client

## 来源依据
- `docs/For_Users/settings.md#Authentication`: "Here you can change your current password."
- `依据通用经验`: API Token 属于敏感凭证，生成后应仅展示一次；连续生成应有合理限制
- `依据实测观察`: Generate API Client 对话框包含 Name 输入框和多层 Permissions 权限树结构，涵盖 all/actions/attachments/boards/cards 等模块

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 生成 API Client/Token_正向 | settings | 用户已登录系统并已进入 Settings ＞ Authentication 页面。 用户已登录系统，位于 Authentication 设置页面。 | 1. 用户点击顶部用户头像下拉菜单中的 Settings<br>2. 在左侧边栏点击 Authentication 进入 Authentication 页面<br>3. 点击 Generate API Client 按钮<br>4. 查看系统弹出的 Client 信息并复制 Token<br>1. 用户直接访问 /settings/authentication<br>2. 点击 Generate API Client 按钮<br>1. 进入 Settings ＞ Authentication 页面<br>2. 点击 "Generate API Client" 按钮<br>3. 在弹出的对话框中输入 Name<br>4. 选择需要的 Permissions（勾选具体权限或全部权限）<br>5. 点击 "Generate" 按钮 | 1. 进入 Authentication 设置页<br>2. Generate API Client 按钮可点击<br>3. 系统生成新的 API Client 并展示 Token<br>4. API Clients 列表中新增一条记录<br>1. 直接进入 Authentication 页<br>2. 生成成功并展示 Token<br>1. 对话框正确弹出，包含 Name 输入框和 Permissions 权限树<br>2. 权限树按模块分组（all, actions, attachments, boards, cards 等），支持子项勾选<br>3. 生成成功后对话框关闭，API Clients 列表出现新条目<br>4. 系统可能一次性展示生成的 Token（需及时复制保存） | `docs/For_Users/settings.md#Authentication`: "Here you can change your current password."<br>`依据通用经验`: API Token 属于敏感凭证，生成后应仅展示一次；连续生成应有合理限制 |
| 生成 API Client/Token_反向 | settings | 用户已登录系统并已进入 Settings ＞ Authentication 页面。 用户已登录系统，位于 Authentication 设置页面。 | 1. 用户在 Authentication 页面连续点击 Generate API Client 按钮多次<br>1. 未登录用户直接访问 /settings/authentication<br>2. 尝试点击 Generate API Client<br>1. 打开 Generate API Client 对话框<br>2. 保持 Name 为空<br>3. 点击 "Generate" 按钮<br>1. 打开 Generate API Client 对话框<br>2. 输入名称<br>3. 取消所有权限勾选<br>4. 点击 "Generate" 按钮<br>1. 未登录状态下直接访问生成入口或模拟请求 | 1. 每次点击均生成独立的 API Client<br>2. 列表中依次增加多条记录<br>3. 或系统对生成频率做限制并给出提示<br>1. 页面被重定向至登录页，无法生成 Client<br>1. 系统提示 Name 为必填项，不允许提交空名称<br>1. 系统提示至少选择一项权限，或生成失败并给出相应提示<br>1. 页面重定向至登录页，未授权用户无法生成 API Client | `docs/For_Users/settings.md#Authentication`: "Here you can change your current password."<br>`依据通用经验`: API Token 属于敏感凭证，生成后应仅展示一次；连续生成应有合理限制 |
