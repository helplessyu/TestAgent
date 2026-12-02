# 打开通知中心页面
by: case_designer, case_prospector
功能点编码: fc-notification-open-center

## 关联功能
- 编码: fc-notification-open-center
- 模块: 通知中心
- 依赖前置功能点: fc-notification-unread-popup, fc-account-local-login, fc-account-sso-github, fc-account-sso-microsoft, gs-account-sso-google

## 前置条件
用户已完成登录，且已成功打开未读通知弹窗或知道通知中心入口路径。
用户已成功登录系统。

## 用例列表

### 从弹窗点击 Open Notification Center 打开通知中心 [正向]
步骤:
1. 登录后点击顶部 Notifications 铃铛图标，展开未读通知弹窗
2. 在弹窗底部或顶部找到并点击 "Open Notification Center" 入口
3. 等待通知中心页面加载完成

预期:
1. 未读通知弹窗正确展开
2. 点击后浏览器导航至通知中心页面
3. 通知中心页面完整加载，展示通知列表（含已读与未读），包含筛选、分页或滚动加载能力

### 直接通过URL访问通知中心页面 [替代]
步骤:
1. 用户已登录
2. 在浏览器地址栏直接输入通知中心对应路由（如 /notifications 等）
3. 按回车键访问

预期:
1. 页面路由正确解析
2. 通知中心页面正常渲染，数据正确加载
3. 页面布局、列表、筛选组件完整呈现

### 通知中心页面无历史通知记录 [边界]
步骤:
1. 注册并登录一个新账号（历史上无任何通知记录）
2. 从未读通知弹窗点击 Open Notification Center 或直接访问通知中心

预期:
1. 通知中心页面正常打开
2. 列表区域显示空状态占位图或文案（如 "No notifications yet"）
3. 空状态下筛选、搜索等控件仍可用，页面不报错

### 未登录直接访问通知中心URL [负向]
步骤:
1. 退出登录或清除会话 Cookie/Token
2. 在浏览器地址栏直接输入通知中心URL并访问

预期:
1. 系统拦截未授权访问，页面不展示通知内容
2. 自动重定向至登录页，或返回 401/403 状态并提示需要登录
3. 重定向后的登录页在成功登录后应能正确跳回原通知中心页面（若支持）

### 会话过期后点击 Open Notification Center [负向]
步骤:
1. 用户已登录并打开未读通知弹窗
2. 等待会话过期（或手动清除 Token）
3. 在弹窗中点击 Open Notification Center

预期:
1. 点击后系统检测到会话已失效
2. 不开放通知中心内容，提示 "会话已过期，请重新登录" 或直接跳转登录页
3. 未读通知弹窗关闭或保持原状，无数据泄露

### 从弹窗进入通知中心 [正向]
步骤:
1. 用户点击顶部 Notifications 铃铛图标打开弹窗
2. 用户在弹窗中点击 "Open Notification Center" 链接

预期:
1. 页面路由切换至 /notifications
2. 页面标题显示 "Notifications"
3. 页面主体在无通知时显示 "No unread notifications"
4. 页面顶部提供 "Notification Actions" 按钮
5. 页面提供 filter 输入框，placeholder 为 "Filter by Project/Board/User/Card/Text/Activity Type..."

### 直接 URL 访问通知中心 [替代]
步骤:
1. 用户在浏览器地址栏直接输入并访问 https://demo.4gaboards.com/notifications

预期:
1. 页面成功加载通知中心，显示内容与从弹窗进入一致
2. 页面路由为 /notifications

### 未登录时直接访问通知中心 [负向]
步骤:
1. 用户未登录
2. 用户直接访问 https://demo.4gaboards.com/notifications

预期:
1. 页面重定向至登录页（/login）
2. 不展示通知中心任何内容

### filter 输入超长字符串 [边界]
步骤:
1. 用户已进入通知中心页面
2. 用户在 filter 输入框输入 300 个重复字符（如 "a" 重复 300 次）

预期:
1. 页面显示 "0 of 0 notifications"
2. 出现 "Clear filter" 按钮
3. 系统无报错、无崩溃

### filter 输入后清空 [边界]
步骤:
1. 用户已在 filter 输入框输入内容并触发过滤
2. 用户点击 "Clear filter" 按钮

预期:
1. filter 输入框内容被清空
2. 页面恢复显示 "No unread notifications"
3. "Clear filter" 按钮消失

### filter 输入 HTML 特殊字符 [负向]
步骤:
1. 用户已进入通知中心页面
2. 用户在 filter 输入框输入 "<script>alert(1)</script>"

预期:
1. 页面不执行脚本，输入内容被正常转义或作为纯文本处理
2. 系统显示 "0 of 0 notifications" 或不匹配结果
3. 无 XSS 弹窗或页面异常

## 来源依据
- `docs/For_Users/card.md#8. Notifications`: "Here you can subscribe or unsubscribe from the notifications on this card. While subscribed you will receive a notification (`bell` icon at the dashboard in the top-right corner) whenever someone adds comment to the card."
- `依据通用经验`: 直接URL访问、空状态展示、未登录拦截、会话过期处理
- `依据实测观察`: 实测从弹窗点击 Open Notification Center 成功跳转至 /notifications，页面含 filter 输入框与 Notification Actions 按钮
- `依据实测观察`: 实测在 filter 中输入 300 个字符后页面显示 "0 of 0 notifications" 并出现 Clear filter 按钮
- `依据实测观察`: 实测未登录时直接访问 /notifications 被重定向至 /login
- `依据通用经验`: 输入过滤框需防范 XSS 与超长输入导致的边界异常

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 打开通知中心页面_正向 | notification | 用户已完成登录，且已成功打开未读通知弹窗或知道通知中心入口路径。 用户已成功登录系统。 | 1. 登录后点击顶部 Notifications 铃铛图标，展开未读通知弹窗<br>2. 在弹窗底部或顶部找到并点击 "Open Notification Center" 入口<br>3. 等待通知中心页面加载完成<br>1. 用户已登录<br>2. 在浏览器地址栏直接输入通知中心对应路由（如 /notifications 等）<br>3. 按回车键访问<br>1. 用户点击顶部 Notifications 铃铛图标打开弹窗<br>2. 用户在弹窗中点击 "Open Notification Center" 链接<br>1. 用户在浏览器地址栏直接输入并访问 https://demo.4gaboards.com/notifications | 1. 未读通知弹窗正确展开<br>2. 点击后浏览器导航至通知中心页面<br>3. 通知中心页面完整加载，展示通知列表（含已读与未读），包含筛选、分页或滚动加载能力<br>1. 页面路由正确解析<br>2. 通知中心页面正常渲染，数据正确加载<br>3. 页面布局、列表、筛选组件完整呈现<br>1. 页面路由切换至 /notifications<br>2. 页面标题显示 "Notifications"<br>3. 页面主体在无通知时显示 "No unread notifications"<br>4. 页面顶部提供 "Notification Actions" 按钮<br>5. 页面提供 filter 输入框，placeholder 为 "Filter by Project/Board/User/Card/Text/Activity Type..."<br>1. 页面成功加载通知中心，显示内容与从弹窗进入一致<br>2. 页面路由为 /notifications | `docs/For_Users/card.md#8. Notifications`: "Here you can subscribe or unsubscribe from the notifications on this card. While subscribed you will receive a notification (`bell` icon at the dashboard in the top-right corner) whenever someone adds comment to the card."<br>`依据通用经验`: 直接URL访问、空状态展示、未登录拦截、会话过期处理<br>`依据通用经验`: 输入过滤框需防范 XSS 与超长输入导致的边界异常 |
| 打开通知中心页面_反向 | notification | 用户已完成登录，且已成功打开未读通知弹窗或知道通知中心入口路径。 用户已成功登录系统。 | 1. 注册并登录一个新账号（历史上无任何通知记录）<br>2. 从未读通知弹窗点击 Open Notification Center 或直接访问通知中心<br>1. 退出登录或清除会话 Cookie/Token<br>2. 在浏览器地址栏直接输入通知中心URL并访问<br>1. 用户已登录并打开未读通知弹窗<br>2. 等待会话过期（或手动清除 Token）<br>3. 在弹窗中点击 Open Notification Center<br>1. 用户未登录<br>2. 用户直接访问 https://demo.4gaboards.com/notifications<br>1. 用户已进入通知中心页面<br>2. 用户在 filter 输入框输入 300 个重复字符（如 "a" 重复 300 次）<br>1. 用户已在 filter 输入框输入内容并触发过滤<br>2. 用户点击 "Clear filter" 按钮<br>1. 用户已进入通知中心页面<br>2. 用户在 filter 输入框输入 "＜script＞alert(1)＜/script＞" | 1. 通知中心页面正常打开<br>2. 列表区域显示空状态占位图或文案（如 "No notifications yet"）<br>3. 空状态下筛选、搜索等控件仍可用，页面不报错<br>1. 系统拦截未授权访问，页面不展示通知内容<br>2. 自动重定向至登录页，或返回 401/403 状态并提示需要登录<br>3. 重定向后的登录页在成功登录后应能正确跳回原通知中心页面（若支持）<br>1. 点击后系统检测到会话已失效<br>2. 不开放通知中心内容，提示 "会话已过期，请重新登录" 或直接跳转登录页<br>3. 未读通知弹窗关闭或保持原状，无数据泄露<br>1. 页面重定向至登录页（/login）<br>2. 不展示通知中心任何内容<br>1. 页面显示 "0 of 0 notifications"<br>2. 出现 "Clear filter" 按钮<br>3. 系统无报错、无崩溃<br>1. filter 输入框内容被清空<br>2. 页面恢复显示 "No unread notifications"<br>3. "Clear filter" 按钮消失<br>1. 页面不执行脚本，输入内容被正常转义或作为纯文本处理<br>2. 系统显示 "0 of 0 notifications" 或不匹配结果<br>3. 无 XSS 弹窗或页面异常 | `docs/For_Users/card.md#8. Notifications`: "Here you can subscribe or unsubscribe from the notifications on this card. While subscribed you will receive a notification (`bell` icon at the dashboard in the top-right corner) whenever someone adds comment to the card."<br>`依据通用经验`: 直接URL访问、空状态展示、未登录拦截、会话过期处理<br>`依据通用经验`: 输入过滤框需防范 XSS 与超长输入导致的边界异常 |
