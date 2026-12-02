# 配置邮件通知类型
by: case_designer, case_prospector
功能点编码: fc-settings-preferences-email-types

## 关联功能
- 编码: fc-settings-preferences-email-types
- 模块: settings
- 依赖前置功能点: fc-account-local-login, fc-notification-unread-popup

## 前置条件
用户已登录系统并已进入 Settings > Preferences 页面，邮件通知功能已启用。
用户已登录系统，位于 Preferences 设置页面，邮件通知已启用。

## 用例列表

### 主流程 - 勾选指定类型 [正向]
步骤:
1. 用户点击顶部用户头像下拉菜单中的 Settings
2. 在左侧边栏点击 Preferences 进入 Preferences 页面
3. 在 Email Notifications Types 区域勾选特定类型（如 Card Moved）
4. 取消勾选另一类型（如 Card Commented）
5. 保存或等待自动保存

预期:
1. 进入 Preferences 设置页
2. Email Notifications Types 区域展示可选类型复选框
3. 勾选/取消操作保存成功
4. 仅勾选类型的事件触发时发送邮件，未勾选类型不发送

### 全选与全不选 [正向]
步骤:
1. 用户在 Email Notifications Types 区域点击全选（如存在）或手动勾选全部类型
2. 再手动取消勾选全部类型

预期:
1. 全选后所有类型事件均发送邮件
2. 全不选后没有任何类型事件发送邮件

### 直接 URL 访问后修改 [替代]
步骤:
1. 用户直接访问 /settings/preferences
2. 修改 Email Notifications Types 的勾选状态

预期:
1. 直接进入 Preferences 页
2. 勾选状态修改生效

### 仅保留一项 [边界]
步骤:
1. 用户在 Email Notifications Types 中仅保留一个类型勾选，其余全部取消
2. 触发保留类型对应的事件

预期:
1. 保存后仅该类型事件发送邮件
2. 其他类型事件不发送邮件

### 未登录访问 [负向]
步骤:
1. 未登录用户直接访问 /settings/preferences

预期:
1. 页面被重定向至登录页

### 全选邮件通知类型 [正向]
步骤:
1. 进入 Settings > Preferences 页面
2. 定位到 Email Notifications Types 行
3. 依次勾选 Instance、User、Project、Board、List、Card、Task、Comment、Attachment

预期:
1. 所有通知类型复选框均变为选中状态
2. Current Value 列更新为全部类型列表
3. 用户可接收到所有类型的邮件通知

### 取消部分邮件通知类型 [正向]
步骤:
1. 进入 Preferences 页面 Email Notifications Types 区域
2. 取消勾选 Project 和 Board 类型

预期:
1. Project 和 Board 复选框变为未选中状态
2. Current Value 列更新为剩余已选类型
3. 用户不再接收 Project 和 Board 类型的邮件通知

### 取消全部邮件通知类型 [边界]
步骤:
1. 进入 Preferences 页面 Email Notifications Types 区域
2. 取消勾选所有通知类型

预期:
1. 所有复选框变为未选中状态
2. Current Value 列显示为空或提示无选中类型
3. 用户不再接收任何类型的邮件通知（等同于关闭邮件通知）

### 未登录修改邮件通知类型 [负向]
步骤:
1. 未登录状态下直接访问 /settings/preferences

预期:
1. 页面重定向至登录页，未授权用户无法修改邮件通知类型

## 来源依据
- `docs/For_Users/settings.md#Preferences`: "In the preferences section you can choose the language in which you will see 4ga Boards."
- `依据通用经验`: 全部取消后应允许保存，系统不会产生邮件；单选时应正常过滤
- `依据实测观察`: Preferences 页面 Email Notifications Types 区域包含 Instance/User/Project/Board/List/Card/Task/Comment/Attachment 复选框，支持多选，修改后即时生效

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 配置邮件通知类型_正向 | settings | 用户已登录系统并已进入 Settings ＞ Preferences 页面，邮件通知功能已启用。 用户已登录系统，位于 Preferences 设置页面，邮件通知已启用。 | 1. 用户点击顶部用户头像下拉菜单中的 Settings<br>2. 在左侧边栏点击 Preferences 进入 Preferences 页面<br>3. 在 Email Notifications Types 区域勾选特定类型（如 Card Moved）<br>4. 取消勾选另一类型（如 Card Commented）<br>5. 保存或等待自动保存<br>1. 用户在 Email Notifications Types 区域点击全选（如存在）或手动勾选全部类型<br>2. 再手动取消勾选全部类型<br>1. 用户直接访问 /settings/preferences<br>2. 修改 Email Notifications Types 的勾选状态<br>1. 进入 Settings ＞ Preferences 页面<br>2. 定位到 Email Notifications Types 行<br>3. 依次勾选 Instance、User、Project、Board、List、Card、Task、Comment、Attachment<br>1. 进入 Preferences 页面 Email Notifications Types 区域<br>2. 取消勾选 Project 和 Board 类型 | 1. 进入 Preferences 设置页<br>2. Email Notifications Types 区域展示可选类型复选框<br>3. 勾选/取消操作保存成功<br>4. 仅勾选类型的事件触发时发送邮件，未勾选类型不发送<br>1. 全选后所有类型事件均发送邮件<br>2. 全不选后没有任何类型事件发送邮件<br>1. 直接进入 Preferences 页<br>2. 勾选状态修改生效<br>1. 所有通知类型复选框均变为选中状态<br>2. Current Value 列更新为全部类型列表<br>3. 用户可接收到所有类型的邮件通知<br>1. Project 和 Board 复选框变为未选中状态<br>2. Current Value 列更新为剩余已选类型<br>3. 用户不再接收 Project 和 Board 类型的邮件通知 | `docs/For_Users/settings.md#Preferences`: "In the preferences section you can choose the language in which you will see 4ga Boards."<br>`依据通用经验`: 全部取消后应允许保存，系统不会产生邮件；单选时应正常过滤 |
| 配置邮件通知类型_反向 | settings | 用户已登录系统并已进入 Settings ＞ Preferences 页面，邮件通知功能已启用。 用户已登录系统，位于 Preferences 设置页面，邮件通知已启用。 | 1. 用户在 Email Notifications Types 中仅保留一个类型勾选，其余全部取消<br>2. 触发保留类型对应的事件<br>1. 未登录用户直接访问 /settings/preferences<br>1. 进入 Preferences 页面 Email Notifications Types 区域<br>2. 取消勾选所有通知类型<br>1. 未登录状态下直接访问 /settings/preferences | 1. 保存后仅该类型事件发送邮件<br>2. 其他类型事件不发送邮件<br>1. 页面被重定向至登录页<br>1. 所有复选框变为未选中状态<br>2. Current Value 列显示为空或提示无选中类型<br>3. 用户不再接收任何类型的邮件通知（等同于关闭邮件通知）<br>1. 页面重定向至登录页，未授权用户无法修改邮件通知类型 | `docs/For_Users/settings.md#Preferences`: "In the preferences section you can choose the language in which you will see 4ga Boards."<br>`依据通用经验`: 全部取消后应允许保存，系统不会产生邮件；单选时应正常过滤 |
