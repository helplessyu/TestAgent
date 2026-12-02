# 查看未读通知弹窗
by: case_designer, case_prospector
功能点编码: fc-notification-unread-popup

## 关联功能
- 编码: fc-notification-unread-popup
- 模块: 通知中心
- 依赖前置功能点: fc-account-local-login, fc-account-sso-github, fc-account-sso-microsoft, gs-account-sso-google

## 前置条件
用户已完成登录并处于看板主界面。
用户已成功登录系统并处于任意内部页面（如 Dashboard、Board 页或通知中心页）。

## 用例列表

### 点击铃铛图标展开未读通知弹窗 [正向]
步骤:
1. 在看板主界面顶部导航栏找到 Notifications 铃铛图标
2. 点击铃铛图标
3. 在弹出的下拉面板中查看未读通知列表

预期:
1. 铃铛图标呈现可点击状态
2. 页面展开未读通知弹窗/下拉面板，显示当前用户的未读通知列表
3. 每条通知展示内容摘要、触发来源及时间信息，未读通知有明显视觉标识（如高亮或圆点）

### 收到新通知后点击红点展开弹窗 [替代]
步骤:
1. 当其他用户在用户订阅的卡片上添加评论
2. 观察顶部铃铛图标出现未读红点/数字角标
3. 点击带红点的铃铛图标

预期:
1. 铃铛图标出现未读数量红点或数字角标
2. 点击后弹窗展开，新通知出现在列表顶部
3. 红点/角标在弹窗打开后消除或更新为实际未读数量

### 无未读通知时点击铃铛图标 [边界]
步骤:
1. 确保当前用户没有任何未读通知（红点已消失）
2. 点击顶部 Notifications 铃铛图标

预期:
1. 铃铛图标无可读红点/数字角标
2. 弹窗仍然展开，显示空状态提示（如 "No notifications" 或 "没有新通知"）
3. 系统不报错、不崩溃，提示文案清晰

### 未登录状态下点击铃铛图标 [负向]
步骤:
1. 在未登录状态（访客或会话已过期）访问看板页面
2. 尝试点击顶部铃铛图标

预期:
1. 铃铛图标不可点击或点击后无响应
2. 若可点击，系统不展开未读通知弹窗
3. 游客模式不暴露通知内容，页面保持当前状态或引导至登录页

### 弹窗展开后连续快速点击铃铛图标 [负向]
步骤:
1. 用户已登录且有未读通知
2. 快速连续多次点击铃铛图标

预期:
1. 系统对重复点击做防抖处理，弹窗状态稳定（打开/关闭逻辑正常）
2. 不出现多个弹窗叠加、不闪烁、不触发异常请求
3. 最终状态由最后一次有效点击决定

### 网络异常时点击铃铛图标查看未读通知 [负向]
步骤:
1. 用户已登录，断开网络连接或模拟弱网环境
2. 点击顶部铃铛图标

预期:
1. 弹窗可能展开但显示加载失败或空状态
2. 系统不阻塞页面其他交互
3. 页面给出网络错误提示（如 "无法加载通知" 或转圈后失败）

### 打开通知弹窗（无未读） [正向]
步骤:
1. 用户点击顶部导航栏的 Notifications 铃铛图标

预期:
1. 页面弹出 Notifications 对话框（dialog）
2. 对话框标题显示 "Notifications"
3. 当无未读通知时，主体显示 "No unread notifications"
4. 对话框内提供 "Open Notification Center" 入口链接
5. 对话框内提供 "Notification Actions" 按钮

### 在通知中心页面再次触发弹窗 [替代]
步骤:
1. 用户已进入通知中心页面（/notifications）
2. 用户点击顶部导航栏的 Notifications 铃铛图标

预期:
1. 同样弹出 Notifications 对话框
2. 弹窗内容与主流程一致，含 "Open Notification Center" 与 "Notification Actions"

### 弹窗外部点击关闭 [边界]
步骤:
1. 用户打开 Notifications 弹窗
2. 用户点击弹窗外的页面区域（如左侧 Add Project 按钮）

预期:
1. Notifications 弹窗自动关闭
2. 被点击的外部元素正常响应（如打开对应功能的对话框）

### 未登录直接访问通知相关路由 [负向]
步骤:
1. 用户未登录
2. 用户在浏览器地址栏直接输入并访问 https://demo.4gaboards.com/notifications

预期:
1. 页面重定向至登录页（/login）
2. 不展示通知弹窗或通知中心内容

### 快速连续点击铃铛 [边界]
步骤:
1. 用户在顶部导航栏连续快速点击 Notifications 铃铛图标两次

预期:
1. 系统不报错
2. 不出现双重弹窗叠加
3. 最终状态与单次点击一致（弹窗呈打开状态）

## 来源依据
- `docs/For_Users/card.md#8. Notifications`: "Here you can subscribe or unsubscribe from the notifications on this card. While subscribed you will receive a notification (`bell` icon at the dashboard in the top-right corner) whenever someone adds comment to the card."
- `依据通用经验`: 无未读通知时的空状态、未登录权限控制、重复点击防抖、网络异常容错
- `依据实测观察`: 实测点击顶部铃铛图标弹出 Notifications 对话框，无未读时主体显示 "No unread notifications"，并包含 Open Notification Center 与 Notification Actions 入口
- `依据实测观察`: 实测未登录时直接访问 /notifications 被重定向至 /login
- `依据通用经验`: 高频重复操作可能引发前端竞态，需验证弹窗单例行为

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 查看未读通知弹窗_正向 | notification | 用户已完成登录并处于看板主界面。 用户已成功登录系统并处于任意内部页面（如 Dashboard、Board 页或通知中心页）。 | 1. 在看板主界面顶部导航栏找到 Notifications 铃铛图标<br>2. 点击铃铛图标<br>3. 在弹出的下拉面板中查看未读通知列表<br>1. 当其他用户在用户订阅的卡片上添加评论<br>2. 观察顶部铃铛图标出现未读红点/数字角标<br>3. 点击带红点的铃铛图标<br>1. 用户点击顶部导航栏的 Notifications 铃铛图标<br>1. 用户已进入通知中心页面（/notifications）<br>2. 用户点击顶部导航栏的 Notifications 铃铛图标 | 1. 铃铛图标呈现可点击状态<br>2. 页面展开未读通知弹窗/下拉面板，显示当前用户的未读通知列表<br>3. 每条通知展示内容摘要、触发来源及时间信息，未读通知有明显视觉标识（如高亮或圆点）<br>1. 铃铛图标出现未读数量红点或数字角标<br>2. 点击后弹窗展开，新通知出现在列表顶部<br>3. 红点/角标在弹窗打开后消除或更新为实际未读数量<br>1. 页面弹出 Notifications 对话框（dialog）<br>2. 对话框标题显示 "Notifications"<br>3. 当无未读通知时，主体显示 "No unread notifications"<br>4. 对话框内提供 "Open Notification Center" 入口链接<br>5. 对话框内提供 "Notification Actions" 按钮<br>1. 同样弹出 Notifications 对话框<br>2. 弹窗内容与主流程一致，含 "Open Notification Center" 与 "Notification Actions" | `docs/For_Users/card.md#8. Notifications`: "Here you can subscribe or unsubscribe from the notifications on this card. While subscribed you will receive a notification (`bell` icon at the dashboard in the top-right corner) whenever someone adds comment to the card."<br>`依据通用经验`: 无未读通知时的空状态、未登录权限控制、重复点击防抖、网络异常容错<br>`依据通用经验`: 高频重复操作可能引发前端竞态，需验证弹窗单例行为 |
| 查看未读通知弹窗_反向 | notification | 用户已完成登录并处于看板主界面。 用户已成功登录系统并处于任意内部页面（如 Dashboard、Board 页或通知中心页）。 | 1. 确保当前用户没有任何未读通知（红点已消失）<br>2. 点击顶部 Notifications 铃铛图标<br>1. 在未登录状态（访客或会话已过期）访问看板页面<br>2. 尝试点击顶部铃铛图标<br>1. 用户已登录且有未读通知<br>2. 快速连续多次点击铃铛图标<br>1. 用户已登录，断开网络连接或模拟弱网环境<br>2. 点击顶部铃铛图标<br>1. 用户打开 Notifications 弹窗<br>2. 用户点击弹窗外的页面区域（如左侧 Add Project 按钮）<br>1. 用户未登录<br>2. 用户在浏览器地址栏直接输入并访问 https://demo.4gaboards.com/notifications<br>1. 用户在顶部导航栏连续快速点击 Notifications 铃铛图标两次 | 1. 铃铛图标无可读红点/数字角标<br>2. 弹窗仍然展开，显示空状态提示（如 "No notifications" 或 "没有新通知"）<br>3. 系统不报错、不崩溃，提示文案清晰<br>1. 铃铛图标不可点击或点击后无响应<br>2. 若可点击，系统不展开未读通知弹窗<br>3. 游客模式不暴露通知内容，页面保持当前状态或引导至登录页<br>1. 系统对重复点击做防抖处理，弹窗状态稳定（打开/关闭逻辑正常）<br>2. 不出现多个弹窗叠加、不闪烁、不触发异常请求<br>3. 最终状态由最后一次有效点击决定<br>1. 弹窗可能展开但显示加载失败或空状态<br>2. 系统不阻塞页面其他交互<br>3. 页面给出网络错误提示（如 "无法加载通知" 或转圈后失败）<br>1. Notifications 弹窗自动关闭<br>2. 被点击的外部元素正常响应（如打开对应功能的对话框）<br>1. 页面重定向至登录页（/login）<br>2. 不展示通知弹窗或通知中心内容<br>1. 系统不报错<br>2. 不出现双重弹窗叠加<br>3. 最终状态与单次点击一致（弹窗呈打开状态） | `docs/For_Users/card.md#8. Notifications`: "Here you can subscribe or unsubscribe from the notifications on this card. While subscribed you will receive a notification (`bell` icon at the dashboard in the top-right corner) whenever someone adds comment to the card."<br>`依据通用经验`: 无未读通知时的空状态、未登录权限控制、重复点击防抖、网络异常容错<br>`依据通用经验`: 高频重复操作可能引发前端竞态，需验证弹窗单例行为 |
