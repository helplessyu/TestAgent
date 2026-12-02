# 自动订阅自己创建的卡片
by: case_designer, case_prospector
功能点编码: fu-settings-subscribe-own-cards

## 关联功能
- 编码: fu-settings-subscribe-own-cards
- 模块: For Users
- 依赖前置功能点: fc-account-local-login

## 前置条件
用户已登录，且当前处于 Settings 页面的 Preferences 板块。
用户已登录，位于 Settings > Preferences 页面

## 用例列表

### 启用自动订阅 [正向]
步骤:
1. 在 Preferences 页面中，找到 "Subscribe to my own cards" 开关。
2. 将该开关切换为启用/ON 状态。

预期:
1. 开关状态变为启用。
2. 此后用户在看板中新创建的卡片将自动处于已订阅状态。

### 禁用自动订阅 [正向]
步骤:
1. 将 "Subscribe to my own cards" 开关切换为禁用/OFF 状态。

预期:
1. 开关状态变为禁用。
2. 此后用户新创建的卡片不再自动订阅，需手动 Subscribe。

### 切换前已创建卡片的状态 [边界]
步骤:
1. 在禁用状态下创建一张卡片。
2. 启用自动订阅开关。
3. 检查之前创建的卡片订阅状态。

预期:
1. 之前创建的卡片保持原有订阅状态（手动订阅或未订阅），不受影响。

### 未登录用户尝试切换 [负向]
步骤:
1. 未登录用户直接访问 /settings/preferences 并切换该开关。

预期:
1. 系统重定向到登录页面。

### 启用自动订阅开关 [正向]
步骤:
1. 在 Preferences 页面找到 "Subscribe to my own cards" 行
2. 点击开关按钮从 Disabled 切换到 Enabled
3. 创建一张新卡片

预期:
1. 开关状态切换为 Enabled
2. 新创建的卡片自动被订阅（卡片详情中显示 Unsubscribe）

### 禁用自动订阅 [替代]
步骤:
1. 将 "Subscribe to my own cards" 开关切换回 Disabled
2. 创建一张新卡片

预期:
1. 开关状态切换为 Disabled
2. 新创建的卡片不自动订阅（显示 Subscribe）

## 来源依据
- `docs/For_Users/settings.md#Preferences`: "You can also set if you want to be automatically subscribed to the cards created by you (see card, card options section)."
- `依据通用经验`: 已有数据不受影响、未登录访问。
- `docs/For_Users/settings.md#Preferences`: "Toggle Subscribe to my own cards to automatically subscribe to cards you create"
- `依据实测观察`: Preferences 中有 "Subscribe to my own cards" 开关，当前状态为 Disabled

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 自动订阅自己创建的卡片_正向 | for_users | 用户已登录，且当前处于 Settings 页面的 Preferences 板块。 用户已登录，位于 Settings ＞ Preferences 页面 | 1. 在 Preferences 页面中，找到 "Subscribe to my own cards" 开关。<br>2. 将该开关切换为启用/ON 状态。<br>1. 将 "Subscribe to my own cards" 开关切换为禁用/OFF 状态。<br>1. 在 Preferences 页面找到 "Subscribe to my own cards" 行<br>2. 点击开关按钮从 Disabled 切换到 Enabled<br>3. 创建一张新卡片<br>1. 将 "Subscribe to my own cards" 开关切换回 Disabled<br>2. 创建一张新卡片 | 1. 开关状态变为启用。<br>2. 此后用户在看板中新创建的卡片将自动处于已订阅状态。<br>1. 开关状态变为禁用。<br>2. 此后用户新创建的卡片不再自动订阅，需手动 Subscribe。<br>1. 开关状态切换为 Enabled<br>2. 新创建的卡片自动被订阅（卡片详情中显示 Unsubscribe）<br>1. 开关状态切换为 Disabled<br>2. 新创建的卡片不自动订阅（显示 Subscribe） | `docs/For_Users/settings.md#Preferences`: "You can also set if you want to be automatically subscribed to the cards created by you (see card, card options section)."<br>`docs/For_Users/settings.md#Preferences`: "Toggle Subscribe to my own cards to automatically subscribe to cards you create"<br>`依据通用经验`: 已有数据不受影响、未登录访问。 |
| 自动订阅自己创建的卡片_反向 | for_users | 用户已登录，且当前处于 Settings 页面的 Preferences 板块。 用户已登录，位于 Settings ＞ Preferences 页面 | 1. 在禁用状态下创建一张卡片。<br>2. 启用自动订阅开关。<br>3. 检查之前创建的卡片订阅状态。<br>1. 未登录用户直接访问 /settings/preferences 并切换该开关。 | 1. 之前创建的卡片保持原有订阅状态（手动订阅或未订阅），不受影响。<br>1. 系统重定向到登录页面。 | `docs/For_Users/settings.md#Preferences`: "You can also set if you want to be automatically subscribed to the cards created by you (see card, card options section)."<br>`docs/For_Users/settings.md#Preferences`: "Toggle Subscribe to my own cards to automatically subscribe to cards you create"<br>`依据通用经验`: 已有数据不受影响、未登录访问。 |
