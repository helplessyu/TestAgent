# 通知批量操作
by: case_designer, case_prospector
功能点编码: fc-notification-actions

## 关联功能
- 编码: fc-notification-actions
- 模块: 通知中心
- 依赖前置功能点: fc-notification-unread-popup, fc-account-local-login, fc-account-sso-github, fc-account-sso-microsoft, gs-account-sso-google

## 前置条件
用户已完成登录，且当前存在至少一条可操作的未读通知，已打开通知中心页面或未读通知弹窗。
用户已成功登录系统，且当前通知列表为空（无未读通知）。

## 用例列表

### 选择多条通知后批量标记为已读 [正向]
步骤:
1. 登录系统后打开通知中心页面或未读通知弹窗
2. 使用复选框或多选手势勾选多条未读通知
3. 点击批量操作按钮（如 "Mark as read"）
4. 确认操作生效

预期:
1. 复选框可多选，已选通知有视觉反馈（高亮或勾选态）
2. 批量操作按钮在选中后变为可用状态
3. 操作完成后，所选通知从未读状态变为已读状态，未读计数相应减少
4. 已读通知在列表中的视觉标识更新（如去除圆点、变灰或移入已读区域）

### 一键全部标记为已读 [替代]
步骤:
1. 登录系统后打开通知中心页面或未读通知弹窗
2. 在不单独选择通知的情况下，点击 "Mark all as read" 或 "全部已读" 按钮
3. 若系统需要确认，点击确认

预期:
1. "全部已读" 按钮醒目可用
2. 操作后所有未读通知统一变为已读状态
3. 顶部铃铛图标的未读红点/数字角标消失或归零
4. 列表刷新后无未读标识，操作成功提示出现（可选 Toast）

### 仅有一条通知时执行批量操作 [边界]
步骤:
1. 确保当前用户仅存在一条未读通知
2. 勾选该条通知并执行批量标记为已读
3. 或直接点击 "全部已读"

预期:
1. 单条通知可被正常勾选，批量操作按钮可用
2. 操作后该条通知变为已读
3. 列表进入空状态或全部已读状态，页面不报错、不卡死

### 未选择任何通知时点击批量操作按钮 [负向]
步骤:
1. 打开通知中心页面或未读通知弹窗
2. 不勾选任何通知
3. 点击批量操作按钮（如 "Mark as read"）

预期:
1. 未选中通知时，批量操作按钮置灰不可点击；或点击后弹出提示 "请先选择通知"
2. 系统不执行任何实际修改操作
3. 通知列表状态保持不变，无网络请求发送或请求被前端拦截

### 批量操作过程中网络中断 [负向]
步骤:
1. 选择多条未读通知并点击批量标记为已读
2. 在请求发送后立即断开网络或模拟超时

预期:
1. 前端展示加载状态（如按钮 Loading、转圈）
2. 请求超时或失败后，前端恢复按钮可用状态并给出错误提示（如 "操作失败，请检查网络后重试"）
3. 已选通知保持原未读状态，数据不出现中间状态（如部分已读），事务一致性可保障或允许重试

### 批量删除通知后刷新列表 [负向]
步骤:
1. 在通知中心选择多条通知（含已读和未读）
2. 点击批量删除/Clear 按钮
3. 确认删除

预期:
1. 删除前系统弹出二次确认对话框（如 "确定删除选中的 N 条通知？"）
2. 确认后选中的通知从列表中移除
3. 若删除后列表为空，页面展示空状态提示；若仍有数据，分页/总数正确更新
4. 被删除通知不可恢复（若系统设计为永久删除），且无关联数据异常

### 在弹窗中打开批量操作菜单 [正向]
步骤:
1. 用户点击顶部 Notifications 铃铛图标打开弹窗
2. 用户在弹窗中点击 "Notification Actions" 按钮

预期:
1. 弹窗内展开二级菜单，展示四个选项："Mark All as Read"、"Mark All as Unread"、"Delete All"、"Delete All Read"

### 在通知中心页面打开批量操作菜单 [替代]
步骤:
1. 用户已进入通知中心页面（/notifications）
2. 用户点击页面顶部的 "Notification Actions" 按钮

预期:
1. 同样展开二级菜单，展示四个选项："Mark All as Read"、"Mark All as Unread"、"Delete All"、"Delete All Read"

### 空状态下执行 Mark All as Read [边界]
步骤:
1. 用户在弹窗中展开 Notification Actions 菜单
2. 用户点击 "Mark All as Read"

预期:
1. 二级菜单自动关闭
2. 页面不弹出错误提示
3. 弹窗仍显示 "No unread notifications"
4. 后端接口返回空数组（items: []），系统运行正常

### 空状态下执行 Delete All [边界]
步骤:
1. 用户在弹窗中展开 Notification Actions 菜单
2. 用户点击 "Delete All"

预期:
1. 二级菜单自动关闭
2. 页面不弹出错误提示
3. 弹窗仍显示 "No unread notifications"
4. 系统运行正常，无崩溃

### 未登录调用批量操作 API [负向]
步骤:
1. 用户未登录
2. 用户直接通过 API 向 /api/notifications 发起 PATCH/DELETE 等批量操作请求

预期:
1. 接口返回 HTTP 401 Unauthorized
2. 响应体包含错误码 "E_UNAUTHORIZED"
3. 不修改任何通知数据

### 快速连续点击批量操作菜单项 [边界]
步骤:
1. 用户展开 Notification Actions 菜单
2. 用户快速连续点击 "Mark All as Read" 两次

预期:
1. 系统不报错
2. 不出现重复请求导致的异常状态
3. 最终状态与单次点击一致

## 来源依据
- `docs/For_Users/card.md#8. Notifications`: "Here you can subscribe or unsubscribe from the notifications on this card. While subscribed you will receive a notification (`bell` icon at the dashboard in the top-right corner) whenever someone adds comment to the card."
- `依据通用经验`: 批量标记已读、一键全部已读、单条边界、未选择时防护、网络中断容错、批量删除二次确认与列表刷新
- `依据实测观察`: 实测 Notification Actions 展开后包含 Mark All as Read、Mark All as Unread、Delete All、Delete All Read 四个选项
- `依据实测观察`: 实测在空通知状态下点击 Mark All as Read，前端无报错，API 返回 items: []
- `依据实测观察`: 实测未登录时调用 /api/notifications 返回 401 E_UNAUTHORIZED
- `依据通用经验`: 高频点击批量操作按钮可能引发重复请求，需验证幂等性与前端容错

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 通知批量操作_正向 | notification | 用户已完成登录，且当前存在至少一条可操作的未读通知，已打开通知中心页面或未读通知弹窗。 用户已成功登录系统，且当前通知列表为空（无未读通知）。 | 1. 登录系统后打开通知中心页面或未读通知弹窗<br>2. 使用复选框或多选手势勾选多条未读通知<br>3. 点击批量操作按钮（如 "Mark as read"）<br>4. 确认操作生效<br>1. 登录系统后打开通知中心页面或未读通知弹窗<br>2. 在不单独选择通知的情况下，点击 "Mark all as read" 或 "全部已读" 按钮<br>3. 若系统需要确认，点击确认<br>1. 用户点击顶部 Notifications 铃铛图标打开弹窗<br>2. 用户在弹窗中点击 "Notification Actions" 按钮<br>1. 用户已进入通知中心页面（/notifications）<br>2. 用户点击页面顶部的 "Notification Actions" 按钮 | 1. 复选框可多选，已选通知有视觉反馈（高亮或勾选态）<br>2. 批量操作按钮在选中后变为可用状态<br>3. 操作完成后，所选通知从未读状态变为已读状态，未读计数相应减少<br>4. 已读通知在列表中的视觉标识更新（如去除圆点、变灰或移入已读区域）<br>1. "全部已读" 按钮醒目可用<br>2. 操作后所有未读通知统一变为已读状态<br>3. 顶部铃铛图标的未读红点/数字角标消失或归零<br>4. 列表刷新后无未读标识，操作成功提示出现（可选 Toast）<br>1. 弹窗内展开二级菜单，展示四个选项："Mark All as Read"、"Mark All as Unread"、"Delete All"、"Delete All Read"<br>1. 同样展开二级菜单，展示四个选项："Mark All as Read"、"Mark All as Unread"、"Delete All"、"Delete All Read" | `docs/For_Users/card.md#8. Notifications`: "Here you can subscribe or unsubscribe from the notifications on this card. While subscribed you will receive a notification (`bell` icon at the dashboard in the top-right corner) whenever someone adds comment to the card."<br>`依据通用经验`: 批量标记已读、一键全部已读、单条边界、未选择时防护、网络中断容错、批量删除二次确认与列表刷新<br>`依据通用经验`: 高频点击批量操作按钮可能引发重复请求，需验证幂等性与前端容错 |
| 通知批量操作_反向 | notification | 用户已完成登录，且当前存在至少一条可操作的未读通知，已打开通知中心页面或未读通知弹窗。 用户已成功登录系统，且当前通知列表为空（无未读通知）。 | 1. 确保当前用户仅存在一条未读通知<br>2. 勾选该条通知并执行批量标记为已读<br>3. 或直接点击 "全部已读"<br>1. 打开通知中心页面或未读通知弹窗<br>2. 不勾选任何通知<br>3. 点击批量操作按钮（如 "Mark as read"）<br>1. 选择多条未读通知并点击批量标记为已读<br>2. 在请求发送后立即断开网络或模拟超时<br>1. 在通知中心选择多条通知（含已读和未读）<br>2. 点击批量删除/Clear 按钮<br>3. 确认删除<br>1. 用户在弹窗中展开 Notification Actions 菜单<br>2. 用户点击 "Mark All as Read"<br>1. 用户在弹窗中展开 Notification Actions 菜单<br>2. 用户点击 "Delete All"<br>1. 用户未登录<br>2. 用户直接通过 API 向 /api/notifications 发起 PATCH/DELETE 等批量操作请求<br>1. 用户展开 Notification Actions 菜单<br>2. 用户快速连续点击 "Mark All as Read" 两次 | 1. 单条通知可被正常勾选，批量操作按钮可用<br>2. 操作后该条通知变为已读<br>3. 列表进入空状态或全部已读状态，页面不报错、不卡死<br>1. 未选中通知时，批量操作按钮置灰不可点击；或点击后弹出提示 "请先选择通知"<br>2. 系统不执行任何实际修改操作<br>3. 通知列表状态保持不变，无网络请求发送或请求被前端拦截<br>1. 前端展示加载状态（如按钮 Loading、转圈）<br>2. 请求超时或失败后，前端恢复按钮可用状态并给出错误提示（如 "操作失败，请检查网络后重试"）<br>3. 已选通知保持原未读状态，数据不出现中间状态（如部分已读），事务一致性可保障或允许重试<br>1. 删除前系统弹出二次确认对话框（如 "确定删除选中的 N 条通知？"）<br>2. 确认后选中的通知从列表中移除<br>3. 若删除后列表为空，页面展示空状态提示；若仍有数据，分页/总数正确更新<br>4. 被删除通知不可恢复（若系统设计为永久删除），且无关联数据异常<br>1. 二级菜单自动关闭<br>2. 页面不弹出错误提示<br>3. 弹窗仍显示 "No unread notifications"<br>4. 后端接口返回空数组（items: []），系统运行正常<br>1. 二级菜单自动关闭<br>2. 页面不弹出错误提示<br>3. 弹窗仍显示 "No unread notifications"<br>4. 系统运行正常，无崩溃<br>1. 接口返回 HTTP 401 Unauthorized<br>2. 响应体包含错误码 "E_UNAUTHORIZED"<br>3. 不修改任何通知数据<br>1. 系统不报错<br>2. 不出现重复请求导致的异常状态<br>3. 最终状态与单次点击一致 | `docs/For_Users/card.md#8. Notifications`: "Here you can subscribe or unsubscribe from the notifications on this card. While subscribed you will receive a notification (`bell` icon at the dashboard in the top-right corner) whenever someone adds comment to the card."<br>`依据通用经验`: 批量标记已读、一键全部已读、单条边界、未选择时防护、网络中断容错、批量删除二次确认与列表刷新<br>`依据通用经验`: 高频点击批量操作按钮可能引发重复请求，需验证幂等性与前端容错 |
