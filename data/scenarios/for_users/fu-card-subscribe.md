# 订阅/取消订阅卡片通知
by: case_designer, case_prospector
功能点编码: fu-card-subscribe

## 关联功能
- 编码: fu-card-subscribe
- 模块: For Users
- 依赖前置功能点: fc-board-view, fu-list-create, fc-card-open-detail

## 前置条件
用户已登录，且位于看板视图并至少有一张卡片
用户已登录，已打开某张卡片的详情视图（Card View），且该用户具有查看该卡片的权限。

## 用例列表

### 订阅卡片通知 [正向]
步骤:
1. 在打开卡片详情的状态下，找到 Notifications 区域。
2. 点击 Subscribe 按钮（或勾选订阅选项）。

预期:
1. Subscribe 按钮状态变为 Unsubscribe（或呈现已订阅 visual indicator）。
2. 后续他人向该卡片添加评论时，用户将在 Dashboard 右上角铃铛图标处收到通知。

### 取消订阅卡片通知 [正向]
步骤:
1. 在已订阅的卡片详情中，找到 Notifications 区域。
2. 点击 Unsubscribe 按钮。

预期:
1. Unsubscribe 按钮状态恢复为 Subscribe。
2. 后续他人向该卡片添加评论时，用户不再收到通知。

### 通过系统设置自动订阅后创建卡片 [替代]
步骤:
1. 在用户 Preferences 设置中开启 "Subscribe to my own cards"。
2. 在看板中新建一张卡片。

预期:
1. 新卡片创建成功后，用户自动处于已订阅状态。
2. 无需手动点击 Subscribe。

### 在无卡片查看权限时尝试订阅 [负向]
步骤:
1. 用户在不具备查看权限的卡片入口（例如通过他人分享的链接）尝试打开卡片。

预期:
1. 系统拒绝访问，卡片详情无法打开，订阅/取消订阅操作不可见。

### 订阅卡片通知 [正向] （来自 case_prospector）
步骤:
1. 在看板视图中点击卡片，打开卡片详情弹窗
2. 在卡片详情顶部区域找到并点击 "Subscribe" 按钮

预期:
1. 卡片详情弹窗正常打开
2. 按钮文字变为 "Unsubscribe"，表示已成功订阅该卡片的通知

### 取消订阅卡片通知 [正向] （来自 case_prospector）
步骤:
1. 在已订阅的卡片详情中，点击 "Unsubscribe" 按钮

预期:
1. 按钮文字变回 "Subscribe"，表示已取消订阅

### 从看板卡片快捷按钮订阅 [替代]
步骤:
1. 在看板视图中，悬停在卡片上观察快捷操作
2. 点击与通知相关的图标/按钮订阅

预期:
1. 卡片上显示订阅状态标识
2. 用户开始接收该卡片的通知

### 未登录用户无法订阅 [负向]
步骤:
1. 未登录状态下尝试访问卡片详情
2. 观察 Subscribe/Unsubscribe 按钮是否可用

预期:
1. 未登录用户被重定向到登录页面，无法执行订阅操作

## 来源依据
- `docs/For_Users/card.md#Card options`: "Notifications: Here you can subscribe or unsubscribe from the notifications on this card. While subscribed you will receive a notification (bell icon at the dashboard in the top-right corner) whenever someone adds comment to the card."
- `docs/For_Users/settings.md#Preferences`: "You can also set if you want to be automatically subscribed to the cards created by you (see card, card options section)."
- `依据通用经验`: 无权限用户不应能访问或操作私有卡片订阅状态。
- `docs/For_Users/card.md#Card options`: "Click the Subscribe/Unsubscribe button to manage card notifications"
- `依据实测观察`: 卡片详情弹窗顶部显示 Subscribe/Unsubscribe 按钮，状态切换即时生效

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 订阅/取消订阅卡片通知_正向 | for_users | 用户已登录，且位于看板视图并至少有一张卡片 用户已登录，已打开某张卡片的详情视图（Card View），且该用户具有查看该卡片的权限。 | 1. 在打开卡片详情的状态下，找到 Notifications 区域。<br>2. 点击 Subscribe 按钮（或勾选订阅选项）。<br>1. 在已订阅的卡片详情中，找到 Notifications 区域。<br>2. 点击 Unsubscribe 按钮。<br>1. 在用户 Preferences 设置中开启 "Subscribe to my own cards"。<br>2. 在看板中新建一张卡片。<br>1. 在看板视图中点击卡片，打开卡片详情弹窗<br>2. 在卡片详情顶部区域找到并点击 "Subscribe" 按钮<br>1. 在已订阅的卡片详情中，点击 "Unsubscribe" 按钮<br>1. 在看板视图中，悬停在卡片上观察快捷操作<br>2. 点击与通知相关的图标/按钮订阅 | 1. Subscribe 按钮状态变为 Unsubscribe（或呈现已订阅 visual indicator）。<br>2. 后续他人向该卡片添加评论时，用户将在 Dashboard 右上角铃铛图标处收到通知。<br>1. Unsubscribe 按钮状态恢复为 Subscribe。<br>2. 后续他人向该卡片添加评论时，用户不再收到通知。<br>1. 新卡片创建成功后，用户自动处于已订阅状态。<br>2. 无需手动点击 Subscribe。<br>1. 卡片详情弹窗正常打开<br>2. 按钮文字变为 "Unsubscribe"，表示已成功订阅该卡片的通知<br>1. 按钮文字变回 "Subscribe"，表示已取消订阅<br>1. 卡片上显示订阅状态标识<br>2. 用户开始接收该卡片的通知 | `docs/For_Users/card.md#Card options`: "Notifications: Here you can subscribe or unsubscribe from the notifications on this card. While subscribed you will receive a notification (bell icon at the dashboard in the top-right corner) whenever someone adds comment to the card."<br>`docs/For_Users/settings.md#Preferences`: "You can also set if you want to be automatically subscribed to the cards created by you (see card, card options section)."<br>`docs/For_Users/card.md#Card options`: "Click the Subscribe/Unsubscribe button to manage card notifications"<br>`依据通用经验`: 无权限用户不应能访问或操作私有卡片订阅状态。 |
| 订阅/取消订阅卡片通知_反向 | for_users | 用户已登录，且位于看板视图并至少有一张卡片 用户已登录，已打开某张卡片的详情视图（Card View），且该用户具有查看该卡片的权限。 | 1. 用户在不具备查看权限的卡片入口（例如通过他人分享的链接）尝试打开卡片。<br>1. 未登录状态下尝试访问卡片详情<br>2. 观察 Subscribe/Unsubscribe 按钮是否可用 | 1. 系统拒绝访问，卡片详情无法打开，订阅/取消订阅操作不可见。<br>1. 未登录用户被重定向到登录页面，无法执行订阅操作 | `docs/For_Users/card.md#Card options`: "Notifications: Here you can subscribe or unsubscribe from the notifications on this card. While subscribed you will receive a notification (bell icon at the dashboard in the top-right corner) whenever someone adds comment to the card."<br>`docs/For_Users/settings.md#Preferences`: "You can also set if you want to be automatically subscribed to the cards created by you (see card, card options section)."<br>`docs/For_Users/card.md#Card options`: "Click the Subscribe/Unsubscribe button to manage card notifications"<br>`依据通用经验`: 无权限用户不应能访问或操作私有卡片订阅状态。 |
