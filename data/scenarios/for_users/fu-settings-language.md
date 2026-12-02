# 切换界面语言
by: case_designer, case_prospector
功能点编码: fu-settings-language

## 关联功能
- 编码: fu-settings-language
- 模块: For Users
- 依赖前置功能点: fc-account-local-login

## 前置条件
用户已登录，且当前处于 Settings 页面的 Preferences 板块。
用户已登录，位于 Settings > Preferences 页面

## 用例列表

### 切换为其他语言 [正向]
步骤:
1. 在 Preferences 页面中，找到 Language 下拉框。
2. 从下拉框中选择另一种语言（例如：从 English 切换到 Polski）。
3. 观察页面变化。

预期:
1. 界面文字切换为选中的语言。
2. 菜单、按钮、提示等文本均显示为切换后的语言。

### 切换回原始语言 [替代]
步骤:
1. 在已切换到其他语言的状态下，再次打开 Language 下拉框。
2. 选择原始语言。

预期:
1. 界面文字恢复为原始语言。

### 刷新页面验证持久性 [边界]
步骤:
1. 切换语言后刷新浏览器页面。

预期:
1. 刷新后界面仍显示切换后的语言，设置已持久化。

### 选择不支持的地区变体 [边界]
步骤:
1. 若下拉框中存在语言变体（如 zh-CN、zh-TW），选择其中一个。

预期:
1. 系统正确加载对应变体的翻译文件，界面显示无乱码。

### 未登录用户尝试切换语言 [负向]
步骤:
1. 未登录用户访问 /settings/preferences 并切换语言。

预期:
1. 系统重定向到登录页面。

### 从下拉菜单选择语言 [正向]
步骤:
1. 在 Preferences 页面找到 "Language" 行
2. 点击 Language 下拉框
3. 从列表中选择一种语言（如 English, Polski）

预期:
1. 下拉列表展开显示可用语言
2. 界面文字切换为所选语言

### 选择 Detect automatically [替代]
步骤:
1. 在 Language 下拉中选择 "Detect automatically"

预期:
1. 界面语言跟随浏览器语言设置

### 选择不支持的浏览器语言 [负向]
步骤:
1. 将浏览器语言设置为一个应用不支持的语言
2. 选择 Detect automatically

预期:
1. 界面回退到默认语言（如 English）

## 来源依据
- `docs/For_Users/settings.md#Preferences`: "In the preferences section you can choose the language in which you will see 4ga Boards."
- `依据通用经验`: 持久化验证、未登录访问。
- `docs/For_Users/settings.md#Preferences`: "Choose the language in which you will see 4ga Boards"
- `依据实测观察`: Preferences 中 Language 下拉默认显示 "Detect automatically"，可切换其他语言

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 切换界面语言_正向 | for_users | 用户已登录，且当前处于 Settings 页面的 Preferences 板块。 用户已登录，位于 Settings ＞ Preferences 页面 | 1. 在 Preferences 页面中，找到 Language 下拉框。<br>2. 从下拉框中选择另一种语言（例如：从 English 切换到 Polski）。<br>3. 观察页面变化。<br>1. 在已切换到其他语言的状态下，再次打开 Language 下拉框。<br>2. 选择原始语言。<br>1. 在 Preferences 页面找到 "Language" 行<br>2. 点击 Language 下拉框<br>3. 从列表中选择一种语言（如 English, Polski）<br>1. 在 Language 下拉中选择 "Detect automatically" | 1. 界面文字切换为选中的语言。<br>2. 菜单、按钮、提示等文本均显示为切换后的语言。<br>1. 界面文字恢复为原始语言。<br>1. 下拉列表展开显示可用语言<br>2. 界面文字切换为所选语言<br>1. 界面语言跟随浏览器语言设置 | `docs/For_Users/settings.md#Preferences`: "In the preferences section you can choose the language in which you will see 4ga Boards."<br>`docs/For_Users/settings.md#Preferences`: "Choose the language in which you will see 4ga Boards"<br>`依据通用经验`: 持久化验证、未登录访问。 |
| 切换界面语言_反向 | for_users | 用户已登录，且当前处于 Settings 页面的 Preferences 板块。 用户已登录，位于 Settings ＞ Preferences 页面 | 1. 切换语言后刷新浏览器页面。<br>1. 若下拉框中存在语言变体（如 zh-CN、zh-TW），选择其中一个。<br>1. 未登录用户访问 /settings/preferences 并切换语言。<br>1. 将浏览器语言设置为一个应用不支持的语言<br>2. 选择 Detect automatically | 1. 刷新后界面仍显示切换后的语言，设置已持久化。<br>1. 系统正确加载对应变体的翻译文件，界面显示无乱码。<br>1. 系统重定向到登录页面。<br>1. 界面回退到默认语言（如 English） | `docs/For_Users/settings.md#Preferences`: "In the preferences section you can choose the language in which you will see 4ga Boards."<br>`docs/For_Users/settings.md#Preferences`: "Choose the language in which you will see 4ga Boards"<br>`依据通用经验`: 持久化验证、未登录访问。 |
