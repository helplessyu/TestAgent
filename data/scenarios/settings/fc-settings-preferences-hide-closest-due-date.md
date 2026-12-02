# 隐藏最近到期日
by: case_designer, case_prospector
功能点编码: fc-settings-preferences-hide-closest-due-date

## 关联功能
- 编码: fc-settings-preferences-hide-closest-due-date
- 模块: settings
- 依赖前置功能点: fc-account-local-login

## 前置条件
用户已登录系统并已进入 Settings > Preferences 页面。
用户已登录系统，位于 Preferences 设置页面，看板中存在带到期日的卡片。

## 用例列表

### 主流程 - 启用隐藏 [正向]
步骤:
1. 用户点击顶部用户头像下拉菜单中的 Settings
2. 在左侧边栏点击 Preferences 进入 Preferences 页面
3. 切换 Hide Closest Due Date 开关为启用状态
4. 保存或等待自动保存
5. 返回看板验证最近到期日是否隐藏

预期:
1. 进入 Preferences 设置页
2. Hide Closest Due Date 开关可正常切换
3. 启用后保存成功
4. 看板及相关位置不再显示最近到期日信息

### 禁用隐藏 [正向]
步骤:
1. 用户在 Preferences 页面将 Hide Closest Due Date 开关切换为禁用状态
2. 保存后返回看板验证

预期:
1. 禁用后保存成功
2. 看板及相关位置恢复显示最近到期日信息

### 直接 URL 访问后修改 [替代]
步骤:
1. 用户直接访问 /settings/preferences
2. 切换 Hide Closest Due Date 开关

预期:
1. 直接进入 Preferences 页
2. 开关状态修改生效

### 无到期日卡片时启用 [边界]
步骤:
1. 用户在当前所有卡片均无到期日的情况下启用 Hide Closest Due Date
2. 保存后返回看板

预期:
1. 设置保存成功
2. 看板正常显示，无异常或报错

### 未登录访问 [负向]
步骤:
1. 未登录用户直接访问 /settings/preferences

预期:
1. 页面被重定向至登录页

### 启用隐藏最近到期日 [正向]
步骤:
1. 进入 Settings > Preferences 页面
2. 定位到 Hide Closest Due Date 行
3. 点击 Toggle 按钮将状态从 Disabled 切换为 Enabled

预期:
1. Toggle 状态从 Disabled 变为 Enabled
2. Current Value 列同步更新为 Enabled
3. 打开卡片模态框后，不再显示最近到期日信息

### 禁用隐藏最近到期日 [正向]
步骤:
1. 进入 Settings > Preferences 页面
2. 定位到 Hide Closest Due Date 行
3. 点击 Toggle 按钮将状态从 Enabled 切换为 Disabled

预期:
1. Toggle 状态从 Enabled 变为 Disabled
2. Current Value 列同步更新为 Disabled
3. 打开卡片模态框后，正常显示最近到期日信息

### 快速连续切换开关 [边界]
步骤:
1. 进入 Preferences 页面
2. 快速连续点击 Hide Closest Due Date 的 Toggle 按钮多次

预期:
1. 系统状态最终与最后一次点击一致
2. 页面无异常，无重复请求导致的错误提示

### 未登录修改该设置 [负向]
步骤:
1. 未登录状态下直接访问 /settings/preferences

预期:
1. 页面重定向至登录页，未授权用户无法修改该设置

## 来源依据
- `docs/For_Users/settings.md#Preferences`: "In the preferences section you can choose the language in which you will see 4ga Boards."
- `依据通用经验`: 开关类偏好应即时生效，无到期日时不应产生异常
- `依据实测观察`: Preferences 页面 Hide Closest Due Date 为 Toggle 开关，当前值为 Disabled，描述为 "Hide closest due date in card modal."

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 隐藏最近到期日_正向 | settings | 用户已登录系统并已进入 Settings ＞ Preferences 页面。 用户已登录系统，位于 Preferences 设置页面，看板中存在带到期日的卡片。 | 1. 用户点击顶部用户头像下拉菜单中的 Settings<br>2. 在左侧边栏点击 Preferences 进入 Preferences 页面<br>3. 切换 Hide Closest Due Date 开关为启用状态<br>4. 保存或等待自动保存<br>5. 返回看板验证最近到期日是否隐藏<br>1. 用户在 Preferences 页面将 Hide Closest Due Date 开关切换为禁用状态<br>2. 保存后返回看板验证<br>1. 用户直接访问 /settings/preferences<br>2. 切换 Hide Closest Due Date 开关<br>1. 进入 Settings ＞ Preferences 页面<br>2. 定位到 Hide Closest Due Date 行<br>3. 点击 Toggle 按钮将状态从 Disabled 切换为 Enabled<br>1. 进入 Settings ＞ Preferences 页面<br>2. 定位到 Hide Closest Due Date 行<br>3. 点击 Toggle 按钮将状态从 Enabled 切换为 Disabled | 1. 进入 Preferences 设置页<br>2. Hide Closest Due Date 开关可正常切换<br>3. 启用后保存成功<br>4. 看板及相关位置不再显示最近到期日信息<br>1. 禁用后保存成功<br>2. 看板及相关位置恢复显示最近到期日信息<br>1. 直接进入 Preferences 页<br>2. 开关状态修改生效<br>1. Toggle 状态从 Disabled 变为 Enabled<br>2. Current Value 列同步更新为 Enabled<br>3. 打开卡片模态框后，不再显示最近到期日信息<br>1. Toggle 状态从 Enabled 变为 Disabled<br>2. Current Value 列同步更新为 Disabled<br>3. 打开卡片模态框后，正常显示最近到期日信息 | `docs/For_Users/settings.md#Preferences`: "In the preferences section you can choose the language in which you will see 4ga Boards."<br>`依据通用经验`: 开关类偏好应即时生效，无到期日时不应产生异常 |
| 隐藏最近到期日_反向 | settings | 用户已登录系统并已进入 Settings ＞ Preferences 页面。 用户已登录系统，位于 Preferences 设置页面，看板中存在带到期日的卡片。 | 1. 用户在当前所有卡片均无到期日的情况下启用 Hide Closest Due Date<br>2. 保存后返回看板<br>1. 未登录用户直接访问 /settings/preferences<br>1. 进入 Preferences 页面<br>2. 快速连续点击 Hide Closest Due Date 的 Toggle 按钮多次<br>1. 未登录状态下直接访问 /settings/preferences | 1. 设置保存成功<br>2. 看板正常显示，无异常或报错<br>1. 页面被重定向至登录页<br>1. 系统状态最终与最后一次点击一致<br>2. 页面无异常，无重复请求导致的错误提示<br>1. 页面重定向至登录页，未授权用户无法修改该设置 | `docs/For_Users/settings.md#Preferences`: "In the preferences section you can choose the language in which you will see 4ga Boards."<br>`依据通用经验`: 开关类偏好应即时生效，无到期日时不应产生异常 |
