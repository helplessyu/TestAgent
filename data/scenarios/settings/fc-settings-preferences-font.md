# 修改详情区字体
by: case_designer, case_prospector
功能点编码: fc-settings-preferences-font

## 关联功能
- 编码: fc-settings-preferences-font
- 模块: settings
- 依赖前置功能点: fc-account-local-login

## 前置条件
用户已登录系统并已进入 Settings > Preferences 页面。
用户已登录系统，位于 Preferences 设置页面。

## 用例列表

### 主流程 - 切换字体 [正向]
步骤:
1. 用户点击顶部用户头像下拉菜单中的 Settings
2. 在左侧边栏点击 Preferences 进入 Preferences 页面
3. 在 Preferred Details Font 下拉框中选择一个字体
4. 保存或等待自动保存
5. 打开卡片详情页查看字体变化

预期:
1. 进入 Preferences 设置页
2. Preferred Details Font 下拉框展示可选字体列表
3. 选择字体后保存成功
4. 卡片详情页字体发生对应变化

执行结果: 过 - 证据: after_change.png, before_change.png

### 直接 URL 访问后修改 [替代]
步骤:
1. 用户直接访问 /settings/preferences
2. 修改 Preferred Details Font 并保存

预期:
1. 直接进入 Preferences 页
2. 字体修改生效，详情页字体更新

执行结果: 过 - 证据: direct_access.png

### 选择首项与末项 [边界]
步骤:
1. 用户在 Preferred Details Font 中选择第一个选项
2. 保存后刷新页面
3. 再选择最后一个选项
4. 保存后刷新页面

预期:
1. 首项选择正常保存，刷新后保持选中
2. 末项选择正常保存，刷新后保持选中

执行结果: 过 - 证据: first_last.png

### 未登录访问 [负向]
步骤:
1. 未登录用户直接访问 /settings/preferences

预期:
1. 页面被重定向至登录页

执行结果: 过 - 证据: unauthenticated_redirect.png

### 切换详情区字体 [正向]
步骤:
1. 进入 Settings > Preferences 页面
2. 定位到 Preferred Details Font 行
3. 点击当前值为 "Default" 的下拉框
4. 在弹出的选项中选择其他可用字体

预期:
1. Preferences 页面正确加载，Preferred Details Font 显示当前值 "Default"
2. 下拉框弹出并展示可选字体列表
3. 选择新字体后，Current Value 列即时更新
4. 进入卡片详情页后，描述和评论区域字体按新设置渲染

执行结果: 过 - 证据: before_change.png, after_change.png

### 恢复默认字体 [正向]
步骤:
1. 当前 Preferred Details Font 已设为非默认值
2. 点击下拉框并选择 "Default"

预期:
1. Current Value 更新为 "Default"
2. 卡片详情页描述和评论区域恢复为默认字体

执行结果: 过 - 证据: reset_default.png

### 下拉框选项边界检查 [边界]
步骤:
1. 点击 Preferred Details Font 下拉框
2. 观察可选选项

预期:
1. 下拉框仅包含系统预定义字体选项，不存在空选项或非法值

执行结果: 过 - 证据: dropdown_options.png

### 未登录修改字体设置 [负向]
步骤:
1. 未登录状态下直接访问 /settings/preferences

预期:
1. 页面重定向至登录页，未授权用户无法修改字体设置

执行结果: 过 - 证据: unauthenticated_redirect.png

## 来源依据
- `docs/For_Users/settings.md#Preferences`: "In the preferences section you can choose the language in which you will see 4ga Boards."
- `依据通用经验`: 字体偏好应持久化并在卡片详情区即时生效
- `依据实测观察`: Preferences 页面 Preferred Details Font 为下拉选择控件，当前值为 Default，描述为 "Select the font you want to use in card description and comments."

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 修改详情区字体_正向 | settings | 用户已登录系统并已进入 Settings ＞ Preferences 页面。 用户已登录系统，位于 Preferences 设置页面。 | 1. 用户点击顶部用户头像下拉菜单中的 Settings<br>2. 在左侧边栏点击 Preferences 进入 Preferences 页面<br>3. 在 Preferred Details Font 下拉框中选择一个字体<br>4. 保存或等待自动保存<br>5. 打开卡片详情页查看字体变化<br>1. 用户直接访问 /settings/preferences<br>2. 修改 Preferred Details Font 并保存<br>1. 进入 Settings ＞ Preferences 页面<br>2. 定位到 Preferred Details Font 行<br>3. 点击当前值为 "Default" 的下拉框<br>4. 在弹出的选项中选择其他可用字体<br>1. 当前 Preferred Details Font 已设为非默认值<br>2. 点击下拉框并选择 "Default" | 1. 进入 Preferences 设置页<br>2. Preferred Details Font 下拉框展示可选字体列表<br>3. 选择字体后保存成功<br>4. 卡片详情页字体发生对应变化<br>1. 直接进入 Preferences 页<br>2. 字体修改生效，详情页字体更新<br>1. Preferences 页面正确加载，Preferred Details Font 显示当前值 "Default"<br>2. 下拉框弹出并展示可选字体列表<br>3. 选择新字体后，Current Value 列即时更新<br>4. 进入卡片详情页后，描述和评论区域字体按新设置渲染<br>1. Current Value 更新为 "Default"<br>2. 卡片详情页描述和评论区域恢复为默认字体 | `docs/For_Users/settings.md#Preferences`: "In the preferences section you can choose the language in which you will see 4ga Boards."<br>`依据通用经验`: 字体偏好应持久化并在卡片详情区即时生效 |
| 修改详情区字体_反向 | settings | 用户已登录系统并已进入 Settings ＞ Preferences 页面。 用户已登录系统，位于 Preferences 设置页面。 | 1. 用户在 Preferred Details Font 中选择第一个选项<br>2. 保存后刷新页面<br>3. 再选择最后一个选项<br>4. 保存后刷新页面<br>1. 未登录用户直接访问 /settings/preferences<br>1. 点击 Preferred Details Font 下拉框<br>2. 观察可选选项<br>1. 未登录状态下直接访问 /settings/preferences | 1. 首项选择正常保存，刷新后保持选中<br>2. 末项选择正常保存，刷新后保持选中<br>1. 页面被重定向至登录页<br>1. 下拉框仅包含系统预定义字体选项，不存在空选项或非法值<br>1. 页面重定向至登录页，未授权用户无法修改字体设置 | `docs/For_Users/settings.md#Preferences`: "In the preferences section you can choose the language in which you will see 4ga Boards."<br>`依据通用经验`: 字体偏好应持久化并在卡片详情区即时生效 |
