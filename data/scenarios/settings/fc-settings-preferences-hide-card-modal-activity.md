# 隐藏卡片模态框活动时间
by: case_designer, case_prospector
功能点编码: fc-settings-preferences-hide-card-modal-activity

## 关联功能
- 编码: fc-settings-preferences-hide-card-modal-activity
- 模块: settings
- 依赖前置功能点: fc-account-local-login

## 前置条件
用户已登录系统并已进入 Settings > Preferences 页面。
用户已登录系统，位于 Preferences 设置页面。

## 用例列表

### 主流程 - 启用隐藏活动时间 [正向]
步骤:
1. 用户点击顶部用户头像下拉菜单中的 Settings
2. 在左侧边栏点击 Preferences 进入 Preferences 页面
3. 切换 Hide Card Modal Activity 开关为启用状态
4. 保存或等待自动保存
5. 打开任意卡片详情页验证活动时间区域是否隐藏

预期:
1. 进入 Preferences 设置页
2. Hide Card Modal Activity 开关可正常切换
3. 启用后保存成功
4. 卡片详情模态框中不再显示活动时间（Activity）区域

### 禁用隐藏 [正向]
步骤:
1. 用户在 Preferences 页面将 Hide Card Modal Activity 开关切换为禁用状态
2. 保存后打开卡片详情页验证

预期:
1. 禁用后保存成功
2. 卡片详情模态框中正常显示活动时间区域

### 直接 URL 访问后修改 [替代]
步骤:
1. 用户直接访问 /settings/preferences
2. 切换 Hide Card Modal Activity 开关

预期:
1. 直接进入 Preferences 页
2. 开关状态修改生效

### 连续快速切换 [边界]
步骤:
1. 用户在 Hide Card Modal Activity 开关上连续快速切换启用/禁用多次
2. 打开卡片详情页验证最终状态

预期:
1. 最终状态与最后一次操作一致
2. 卡片详情页活动时间区域显示/隐藏与最终状态匹配
3. 页面无报错或状态错乱

### 未登录访问 [负向]
步骤:
1. 未登录用户直接访问 /settings/preferences

预期:
1. 页面被重定向至登录页

### 启用隐藏卡片模态框活动时间 [正向]
步骤:
1. 进入 Settings > Preferences 页面
2. 定位到 Hide Card Modal Activity 行
3. 点击 Toggle 按钮将状态从 Disabled 切换为 Enabled

预期:
1. Toggle 状态从 Disabled 变为 Enabled
2. Current Value 列同步更新为 Enabled
3. 打开卡片模态框后，不再显示 created 和 updated 时间信息

### 禁用隐藏卡片模态框活动时间 [正向]
步骤:
1. 进入 Settings > Preferences 页面
2. 定位到 Hide Card Modal Activity 行
3. 点击 Toggle 按钮将状态从 Enabled 切换为 Disabled

预期:
1. Toggle 状态从 Enabled 变为 Disabled
2. Current Value 列同步更新为 Disabled
3. 打开卡片模态框后，正常显示 created 和 updated 时间信息

### 快速连续切换开关 [边界]
步骤:
1. 进入 Preferences 页面
2. 快速连续点击 Hide Card Modal Activity 的 Toggle 按钮多次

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
- `依据通用经验`: 开关类偏好应即时生效，UI 元素显示/隐藏应与设置一致
- `依据实测观察`: Preferences 页面 Hide Card Modal Activity 为 Toggle 开关，当前值为 Disabled，描述为 "Hide created and updated in card modal."

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 隐藏卡片模态框活动时间_正向 | settings | 用户已登录系统并已进入 Settings ＞ Preferences 页面。 用户已登录系统，位于 Preferences 设置页面。 | 1. 用户点击顶部用户头像下拉菜单中的 Settings<br>2. 在左侧边栏点击 Preferences 进入 Preferences 页面<br>3. 切换 Hide Card Modal Activity 开关为启用状态<br>4. 保存或等待自动保存<br>5. 打开任意卡片详情页验证活动时间区域是否隐藏<br>1. 用户在 Preferences 页面将 Hide Card Modal Activity 开关切换为禁用状态<br>2. 保存后打开卡片详情页验证<br>1. 用户直接访问 /settings/preferences<br>2. 切换 Hide Card Modal Activity 开关<br>1. 进入 Settings ＞ Preferences 页面<br>2. 定位到 Hide Card Modal Activity 行<br>3. 点击 Toggle 按钮将状态从 Disabled 切换为 Enabled<br>1. 进入 Settings ＞ Preferences 页面<br>2. 定位到 Hide Card Modal Activity 行<br>3. 点击 Toggle 按钮将状态从 Enabled 切换为 Disabled | 1. 进入 Preferences 设置页<br>2. Hide Card Modal Activity 开关可正常切换<br>3. 启用后保存成功<br>4. 卡片详情模态框中不再显示活动时间（Activity）区域<br>1. 禁用后保存成功<br>2. 卡片详情模态框中正常显示活动时间区域<br>1. 直接进入 Preferences 页<br>2. 开关状态修改生效<br>1. Toggle 状态从 Disabled 变为 Enabled<br>2. Current Value 列同步更新为 Enabled<br>3. 打开卡片模态框后，不再显示 created 和 updated 时间信息<br>1. Toggle 状态从 Enabled 变为 Disabled<br>2. Current Value 列同步更新为 Disabled<br>3. 打开卡片模态框后，正常显示 created 和 updated 时间信息 | `docs/For_Users/settings.md#Preferences`: "In the preferences section you can choose the language in which you will see 4ga Boards."<br>`依据通用经验`: 开关类偏好应即时生效，UI 元素显示/隐藏应与设置一致 |
| 隐藏卡片模态框活动时间_反向 | settings | 用户已登录系统并已进入 Settings ＞ Preferences 页面。 用户已登录系统，位于 Preferences 设置页面。 | 1. 用户在 Hide Card Modal Activity 开关上连续快速切换启用/禁用多次<br>2. 打开卡片详情页验证最终状态<br>1. 未登录用户直接访问 /settings/preferences<br>1. 进入 Preferences 页面<br>2. 快速连续点击 Hide Card Modal Activity 的 Toggle 按钮多次<br>1. 未登录状态下直接访问 /settings/preferences | 1. 最终状态与最后一次操作一致<br>2. 卡片详情页活动时间区域显示/隐藏与最终状态匹配<br>3. 页面无报错或状态错乱<br>1. 页面被重定向至登录页<br>1. 系统状态最终与最后一次点击一致<br>2. 页面无异常，无重复请求导致的错误提示<br>1. 页面重定向至登录页，未授权用户无法修改该设置 | `docs/For_Users/settings.md#Preferences`: "In the preferences section you can choose the language in which you will see 4ga Boards."<br>`依据通用经验`: 开关类偏好应即时生效，UI 元素显示/隐藏应与设置一致 |
