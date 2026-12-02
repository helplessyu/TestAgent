# 切换密码可见性
by: case_designer, case_prospector
功能点编码: fc-account-password-toggle-visibility

## 关联功能
- 编码: fc-account-password-toggle-visibility
- 模块: 登录与注册
- 依赖前置功能点: 无

## 前置条件
- 浏览器可访问登录或注册页面
1. 用户处于 /login 或 /register 页面。
2. 密码输入框中已有或正准备输入密码字符。

## 用例列表

### 切换为明文可见 [正向]
步骤:
1. 访问 /login 或 /register 页面。
2. 在密码输入框中输入任意字符。
3. 点击密码输入框旁的 "Toggle password visibility" 按钮（通常为眼睛图标）。

预期:
1. 密码输入框中的字符由掩码（如 "•" 或 "*"）变为明文显示。
2. Toggle 按钮的图标状态发生变化（如眼睛睁开变为眼睛闭合或划线眼睛）。
3. 光标保持在密码输入框内，输入焦点不丢失。

### 切换回掩码隐藏 [正向]
步骤:
1. 在密码输入框已切换为明文显示的状态下。
2. 再次点击 "Toggle password visibility" 按钮。

预期:
1. 密码输入框中的字符由明文重新变为掩码显示。
2. Toggle 按钮的图标状态恢复为初始状态。
3. 输入框内容保持不变，未发生字符丢失或篡改。

### 注册页密码可见性切换 [替代]
步骤:
1. 访问 /register 页面。
2. 在密码输入框中输入字符。
3. 点击 "Toggle password visibility" 按钮。

预期:
1. 密码明文显示，功能与登录页一致。
2. 再次点击可切换回掩码。

### 快速连续点击切换 [边界]
步骤:
1. 访问 /login 页面，在密码输入框输入 "Test123! "。
2. 快速连续点击 "Toggle password visibility" 按钮 5 次以上。

预期:
1. 每次点击后密码显示状态正确交替切换（明文→掩码→明文…）。
2. 最终状态与最后一次点击操作对应。
3. 输入框内容完整无丢失，页面无卡顿或脚本错误。

### 空密码框切换 [负向]
步骤:
1. 访问 /login 页面。
2. 确保密码输入框为空（未输入任何字符）。
3. 点击 "Toggle password visibility" 按钮。

预期:
1. 页面无异常报错。
2. Toggle 按钮图标状态可能发生变化，但密码框内容仍为空。
3. 后续输入字符时，若当前为明文状态则明文显示，若为掩码状态则掩码显示。

### 登录页切换密码可见 [正向]
步骤:
1. 访问 /login
2. 在 Password 字段输入任意字符
3. 点击 "Toggle password visibility" 按钮

预期:
1. Password 字段从密文（圆点）切换为明文显示
2. 按钮图标发生变化（从闭眼变为睁眼或反之）

### 登录页再次切换密码隐藏 [正向]
步骤:
1. 在登录页已显示明文密码的状态下
2. 再次点击 "Toggle password visibility" 按钮

预期:
1. Password 字段从明文恢复为密文（圆点）
2. 按钮图标恢复为原始状态

### 注册页切换密码可见 [正向]
步骤:
1. 访问 /register
2. 在 Password 字段输入任意字符
3. 点击 "Toggle password visibility" 按钮

预期:
1. Password 字段从密文切换为明文显示
2. 按钮图标发生变化

### 空密码字段时切换 [边界]
步骤:
1. 访问 /login
2. 保持 Password 字段为空
3. 点击 "Toggle password visibility" 按钮

预期:
1. 按钮点击正常响应
2. 无异常报错

## 来源依据
- `docs/Getting_Started/account.md#Login screen`: 登录页包含密码输入框及相关交互元素。
- `docs/Getting_Started/account.md#Registration screen`: 注册页包含密码输入框及相关交互元素。
- `依据通用经验`: 快速连续点击、空密码框切换是 UI 交互的典型边界与负向场景。
- `依据实测观察`: 登录页和注册页的 Password 字段旁均有 Toggle password visibility 按钮
- `依据实测观察`: 点击按钮后图标发生变化（ref 从 e15 变为 e37），推测输入框 type 在 password 与 text 之间切换
- `依据通用经验`: 密码可见性切换是标准 UX 组件，需在登录和注册页面均可用

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 切换密码可见性_正向 | account | - 浏览器可访问登录或注册页面 1. 用户处于 /login 或 /register 页面。 2. 密码输入框中已有或正准备输入密码字符。 | 1. 访问 /login 或 /register 页面。<br>2. 在密码输入框中输入任意字符。<br>3. 点击密码输入框旁的 "Toggle password visibility" 按钮（通常为眼睛图标）。<br>1. 在密码输入框已切换为明文显示的状态下。<br>2. 再次点击 "Toggle password visibility" 按钮。<br>1. 访问 /register 页面。<br>2. 在密码输入框中输入字符。<br>3. 点击 "Toggle password visibility" 按钮。<br>1. 访问 /login<br>2. 在 Password 字段输入任意字符<br>3. 点击 "Toggle password visibility" 按钮<br>1. 在登录页已显示明文密码的状态下<br>2. 再次点击 "Toggle password visibility" 按钮<br>1. 访问 /register<br>2. 在 Password 字段输入任意字符<br>3. 点击 "Toggle password visibility" 按钮 | 1. 密码输入框中的字符由掩码（如 "•" 或 "*"）变为明文显示。<br>2. Toggle 按钮的图标状态发生变化（如眼睛睁开变为眼睛闭合或划线眼睛）。<br>3. 光标保持在密码输入框内，输入焦点不丢失。<br>1. 密码输入框中的字符由明文重新变为掩码显示。<br>2. Toggle 按钮的图标状态恢复为初始状态。<br>3. 输入框内容保持不变，未发生字符丢失或篡改。<br>1. 密码明文显示，功能与登录页一致。<br>2. 再次点击可切换回掩码。<br>1. Password 字段从密文（圆点）切换为明文显示<br>2. 按钮图标发生变化（从闭眼变为睁眼或反之）<br>1. Password 字段从明文恢复为密文（圆点）<br>2. 按钮图标恢复为原始状态<br>1. Password 字段从密文切换为明文显示<br>2. 按钮图标发生变化 | `docs/Getting_Started/account.md#Login screen`: 登录页包含密码输入框及相关交互元素。<br>`docs/Getting_Started/account.md#Registration screen`: 注册页包含密码输入框及相关交互元素。<br>`依据通用经验`: 快速连续点击、空密码框切换是 UI 交互的典型边界与负向场景。<br>`依据通用经验`: 密码可见性切换是标准 UX 组件，需在登录和注册页面均可用 |
| 切换密码可见性_反向 | account | - 浏览器可访问登录或注册页面 1. 用户处于 /login 或 /register 页面。 2. 密码输入框中已有或正准备输入密码字符。 | 1. 访问 /login 页面，在密码输入框输入 "Test123! "。<br>2. 快速连续点击 "Toggle password visibility" 按钮 5 次以上。<br>1. 访问 /login 页面。<br>2. 确保密码输入框为空（未输入任何字符）。<br>3. 点击 "Toggle password visibility" 按钮。<br>1. 访问 /login<br>2. 保持 Password 字段为空<br>3. 点击 "Toggle password visibility" 按钮 | 1. 每次点击后密码显示状态正确交替切换（明文→掩码→明文…）。<br>2. 最终状态与最后一次点击操作对应。<br>3. 输入框内容完整无丢失，页面无卡顿或脚本错误。<br>1. 页面无异常报错。<br>2. Toggle 按钮图标状态可能发生变化，但密码框内容仍为空。<br>3. 后续输入字符时，若当前为明文状态则明文显示，若为掩码状态则掩码显示。<br>1. 按钮点击正常响应<br>2. 无异常报错 | `docs/Getting_Started/account.md#Login screen`: 登录页包含密码输入框及相关交互元素。<br>`docs/Getting_Started/account.md#Registration screen`: 注册页包含密码输入框及相关交互元素。<br>`依据通用经验`: 快速连续点击、空密码框切换是 UI 交互的典型边界与负向场景。<br>`依据通用经验`: 密码可见性切换是标准 UX 组件，需在登录和注册页面均可用 |
