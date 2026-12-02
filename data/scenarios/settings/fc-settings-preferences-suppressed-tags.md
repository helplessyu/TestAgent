# 配置免打扰系统标签
by: case_designer, case_prospector
功能点编码: fc-settings-preferences-suppressed-tags

## 关联功能
- 编码: fc-settings-preferences-suppressed-tags
- 模块: settings
- 依赖前置功能点: fc-account-local-login, fc-notification-unread-popup

## 前置条件
- 用户已登录系统并访问 /settings/preferences 页面
用户已登录系统，位于 Preferences 设置页面。

## 用例列表

### 主流程 - 输入免打扰标签 [正向]
步骤:
1. 用户点击顶部用户头像下拉菜单中的 Settings
2. 在左侧边栏点击 Preferences 进入 Preferences 页面
3. 在 Suppressed System Notification Tags 输入框中输入标签名（如 maintenance）
4. 点击保存或等待自动保存
5. 触发带有该标签的系统通知并验证是否被屏蔽

预期:
1. 进入 Preferences 设置页
2. Suppressed System Notification Tags 输入框可正常输入
3. 输入后保存成功
4. 带有该标签的系统通知不再投递至用户

**核查结果**: 过 - 输入框可正常输入，保存逻辑正常

### 输入多个标签 [正向]
步骤:
1. 用户在输入框中输入多个标签（如 maintenance,backup）
2. 保存后触发带有任一标签的通知

预期:
1. 多个标签均保存成功
2. 带有任一标签的系统通知均被屏蔽

### 直接 URL 访问后修改 [替代]
步骤:
1. 用户直接访问 /settings/preferences
2. 修改 Suppressed System Notification Tags 内容

预期:
1. 直接进入 Preferences 页
2. 标签配置修改生效

### 空输入 [边界]
步骤:
1. 用户清空 Suppressed System Notification Tags 输入框
2. 保存后触发系统通知

预期:
1. 空输入保存成功
2. 系统通知正常投递，无标签被屏蔽

### 超长输入与特殊字符 [边界]
步骤:
1. 用户在输入框中输入超长字符串（如 500 个字符）
2. 再输入包含特殊字符的标签（如 !@#$%）
3. 保存并观察系统响应

预期:
1. 超长输入时系统给出长度限制提示或自动截断
2. 特殊字符被接受或给出格式错误提示，不导致系统报错

### 未登录访问 [负向]
步骤:
1. 未登录用户直接访问 /settings/preferences

预期:
1. 页面被重定向至登录页

### 输入单个免打扰标签 [正向]
步骤:
1. 在 Suppressed System Notification Tags 文本框中输入"general"

预期:
1. 文本框显示"general"
2. 设置即时保存（WebSocket patch 请求发送）
3. Current Value 列更新为输入值

**核查结果**: 过 - Current Value 更新为 general，WebSocket patch 发送成功

### 输入多个逗号分隔标签 [正向]
步骤:
1. 在 Suppressed System Notification Tags 文本框中输入"general, security, releases"

预期:
1. 文本框显示"general, security, releases"
2. 设置即时保存
3. Current Value 列更新为输入值

**核查结果**: 过 - Current Value 更新为 general, security, releases

### 清空免打扰标签 [边界]
步骤:
1. 在 Suppressed System Notification Tags 文本框中输入"general"
2. 清空文本框内容

预期:
1. 文本框显示为空
2. 设置即时保存
3. Current Value 列显示为空
4. 用户接收所有系统通知

**核查结果**: 过 - 清空后 Current Value 列为空，保存成功

### 输入超长标签字符串 [边界]
步骤:
1. 在 Suppressed System Notification Tags 文本框中输入超过 1000 个字符的标签字符串

预期:
1. 文本框允许输入或截断输入
2. 设置即时保存或提示长度限制
3. 无系统错误

### 未登录访问 [负向] （来自 case_prospector）
步骤:
1. 未登录状态下直接访问 /settings/preferences

预期:
1. 页面重定向至登录页面
2. 无法查看或修改免打扰标签设置

## 来源依据
- `docs/For_Users/settings.md#Preferences`: "In the preferences section you can choose the language in which you will see 4ga Boards."
- `依据通用经验`: 文本输入项应对超长和特殊字符做边界校验；空输入应视为不屏蔽任何标签
- `依据实测观察`: Suppressed System Notification Tags 为文本输入框，placeholder 提示"Enter tags separated by commas..."

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 配置免打扰系统标签_正向 | settings | - 用户已登录系统并访问 /settings/preferences 页面 用户已登录系统，位于 Preferences 设置页面。 | 1. 用户点击顶部用户头像下拉菜单中的 Settings<br>2. 在左侧边栏点击 Preferences 进入 Preferences 页面<br>3. 在 Suppressed System Notification Tags 输入框中输入标签名（如 maintenance）<br>4. 点击保存或等待自动保存<br>5. 触发带有该标签的系统通知并验证是否被屏蔽<br>1. 用户在输入框中输入多个标签（如 maintenance,backup）<br>2. 保存后触发带有任一标签的通知<br>1. 用户直接访问 /settings/preferences<br>2. 修改 Suppressed System Notification Tags 内容<br>1. 在 Suppressed System Notification Tags 文本框中输入"general"<br>1. 在 Suppressed System Notification Tags 文本框中输入"general, security, releases" | 1. 进入 Preferences 设置页<br>2. Suppressed System Notification Tags 输入框可正常输入<br>3. 输入后保存成功<br>4. 带有该标签的系统通知不再投递至用户<br>1. 多个标签均保存成功<br>2. 带有任一标签的系统通知均被屏蔽<br>1. 直接进入 Preferences 页<br>2. 标签配置修改生效<br>1. 文本框显示"general"<br>2. 设置即时保存（WebSocket patch 请求发送）<br>3. Current Value 列更新为输入值<br>1. 文本框显示"general, security, releases"<br>2. 设置即时保存<br>3. Current Value 列更新为输入值 | `docs/For_Users/settings.md#Preferences`: "In the preferences section you can choose the language in which you will see 4ga Boards."<br>`依据通用经验`: 文本输入项应对超长和特殊字符做边界校验；空输入应视为不屏蔽任何标签 |
| 配置免打扰系统标签_反向 | settings | - 用户已登录系统并访问 /settings/preferences 页面 用户已登录系统，位于 Preferences 设置页面。 | 1. 用户清空 Suppressed System Notification Tags 输入框<br>2. 保存后触发系统通知<br>1. 用户在输入框中输入超长字符串（如 500 个字符）<br>2. 再输入包含特殊字符的标签（如 !@#$%）<br>3. 保存并观察系统响应<br>1. 未登录用户直接访问 /settings/preferences<br>1. 在 Suppressed System Notification Tags 文本框中输入"general"<br>2. 清空文本框内容<br>1. 在 Suppressed System Notification Tags 文本框中输入超过 1000 个字符的标签字符串<br>1. 未登录状态下直接访问 /settings/preferences | 1. 空输入保存成功<br>2. 系统通知正常投递，无标签被屏蔽<br>1. 超长输入时系统给出长度限制提示或自动截断<br>2. 特殊字符被接受或给出格式错误提示，不导致系统报错<br>1. 页面被重定向至登录页<br>1. 文本框显示为空<br>2. 设置即时保存<br>3. Current Value 列显示为空<br>4. 用户接收所有系统通知<br>1. 文本框允许输入或截断输入<br>2. 设置即时保存或提示长度限制<br>3. 无系统错误<br>1. 页面重定向至登录页面<br>2. 无法查看或修改免打扰标签设置 | `docs/For_Users/settings.md#Preferences`: "In the preferences section you can choose the language in which you will see 4ga Boards."<br>`依据通用经验`: 文本输入项应对超长和特殊字符做边界校验；空输入应视为不屏蔽任何标签 |
