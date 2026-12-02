# 配置通知类型
by: case_designer, case_prospector
功能点编码: fc-settings-preferences-notif-types

## 关联功能
- 编码: fc-settings-preferences-notif-types
- 模块: settings
- 依赖前置功能点: fc-account-local-login, fc-notification-unread-popup

## 前置条件
- 用户已登录系统并访问 /settings/preferences 页面
用户已登录系统，位于 Preferences 设置页面。

## 用例列表

### 主流程 - 勾选指定通知类型 [正向]
步骤:
1. 用户点击顶部用户头像下拉菜单中的 Settings
2. 在左侧边栏点击 Preferences 进入 Preferences 页面
3. 在 Notification Types 区域勾选特定类型
4. 取消勾选另一类型
5. 保存或等待自动保存

预期:
1. 进入 Preferences 设置页
2. Notification Types 区域展示可选类型复选框
3. 勾选/取消操作保存成功
4. 仅勾选类型的事件在通知中心出现，未勾选类型不出现

### 全选与全不选 [正向]
步骤:
1. 用户在 Notification Types 区域手动勾选全部类型
2. 再手动取消勾选全部类型

预期:
1. 全选后所有类型事件均产生通知
2. 全不选后没有任何类型事件产生通知

### 直接 URL 访问后修改 [替代]
步骤:
1. 用户直接访问 /settings/preferences
2. 修改 Notification Types 的勾选状态

预期:
1. 直接进入 Preferences 页
2. 勾选状态修改生效

### 仅保留一项 [边界]
步骤:
1. 用户在 Notification Types 中仅保留一个类型勾选，其余全部取消
2. 触发保留类型对应的事件

预期:
1. 保存后仅该类型事件产生通知
2. 其他类型事件不产生通知

### 未登录访问 [负向]
步骤:
1. 未登录用户直接访问 /settings/preferences

预期:
1. 页面被重定向至登录页

### 全选通知类型 [正向]
步骤:
1. 在 Notification Types 区域勾选全部复选框（Instance/User/Project/Board/List/Card/Task/Comment/Attachment）

预期:
1. 所有复选框均显示已勾选状态
2. Current Value 列显示全部通知类型
3. 设置即时保存

### 取消部分通知类型 [正向]
步骤:
1. 取消勾选 Project 复选框
2. 取消勾选 Board 复选框

预期:
1. Project 和 Board 复选框变为未勾选状态
2. Current Value 列更新为剩余已勾选类型
3. 设置即时保存

### 全部取消通知类型 [边界]
步骤:
1. 依次取消勾选所有通知类型复选框

预期:
1. 所有复选框均变为未勾选状态
2. Current Value 列显示为空或提示无选中项
3. 设置即时保存，系统允许不接收任何通知

### 未登录访问 [负向] （来自 case_prospector）
步骤:
1. 未登录状态下直接访问 /settings/preferences

预期:
1. 页面重定向至登录页面
2. 无法查看或修改通知类型设置

## 来源依据
- `docs/For_Users/settings.md#Preferences`: "In the preferences section you can choose the language in which you will see 4ga Boards."
- `依据通用经验`: 通知类型应允许全不选，系统不报错；单选时应正常过滤
- `依据实测观察`: Notification Types 复选框组包含 Instance/User/Project/Board/List/Card/Task/Comment/Attachment，支持多选和取消，变更即时生效

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 配置通知类型_正向 | settings | - 用户已登录系统并访问 /settings/preferences 页面 用户已登录系统，位于 Preferences 设置页面。 | 1. 用户点击顶部用户头像下拉菜单中的 Settings<br>2. 在左侧边栏点击 Preferences 进入 Preferences 页面<br>3. 在 Notification Types 区域勾选特定类型<br>4. 取消勾选另一类型<br>5. 保存或等待自动保存<br>1. 用户在 Notification Types 区域手动勾选全部类型<br>2. 再手动取消勾选全部类型<br>1. 用户直接访问 /settings/preferences<br>2. 修改 Notification Types 的勾选状态<br>1. 在 Notification Types 区域勾选全部复选框（Instance/User/Project/Board/List/Card/Task/Comment/Attachment）<br>1. 取消勾选 Project 复选框<br>2. 取消勾选 Board 复选框 | 1. 进入 Preferences 设置页<br>2. Notification Types 区域展示可选类型复选框<br>3. 勾选/取消操作保存成功<br>4. 仅勾选类型的事件在通知中心出现，未勾选类型不出现<br>1. 全选后所有类型事件均产生通知<br>2. 全不选后没有任何类型事件产生通知<br>1. 直接进入 Preferences 页<br>2. 勾选状态修改生效<br>1. 所有复选框均显示已勾选状态<br>2. Current Value 列显示全部通知类型<br>3. 设置即时保存<br>1. Project 和 Board 复选框变为未勾选状态<br>2. Current Value 列更新为剩余已勾选类型<br>3. 设置即时保存 | `docs/For_Users/settings.md#Preferences`: "In the preferences section you can choose the language in which you will see 4ga Boards."<br>`依据通用经验`: 通知类型应允许全不选，系统不报错；单选时应正常过滤 |
| 配置通知类型_反向 | settings | - 用户已登录系统并访问 /settings/preferences 页面 用户已登录系统，位于 Preferences 设置页面。 | 1. 用户在 Notification Types 中仅保留一个类型勾选，其余全部取消<br>2. 触发保留类型对应的事件<br>1. 未登录用户直接访问 /settings/preferences<br>1. 依次取消勾选所有通知类型复选框<br>1. 未登录状态下直接访问 /settings/preferences | 1. 保存后仅该类型事件产生通知<br>2. 其他类型事件不产生通知<br>1. 页面被重定向至登录页<br>1. 所有复选框均变为未勾选状态<br>2. Current Value 列显示为空或提示无选中项<br>3. 设置即时保存，系统允许不接收任何通知<br>1. 页面重定向至登录页面<br>2. 无法查看或修改通知类型设置 | `docs/For_Users/settings.md#Preferences`: "In the preferences section you can choose the language in which you will see 4ga Boards."<br>`依据通用经验`: 通知类型应允许全不选，系统不报错；单选时应正常过滤 |
