# 隐藏/展开卡片描述
by: case_designer, case_prospector
功能点编码: fu-card-description-toggle

## 关联功能
- 编码: fu-card-description-toggle
- 模块: For Users
- 依赖前置功能点: fc-board-view, fu-list-create, fc-card-open-detail

## 前置条件
用户已登录并进入看板视图，卡片详情已打开，卡片包含描述内容。
用户已登录，已进入看板并存在卡片

## 用例列表

### 隐藏卡片描述 [正向]
步骤:
1. 打开包含描述内容的卡片详情
2. 在 Description 区标题旁点击 "-"（折叠）图标

预期:
1. 卡片详情打开，描述内容可见
2. 描述内容被折叠隐藏，只显示 Description 标题

### 展开卡片描述 [正向]
步骤:
1. 打开卡片详情，Description 区已折叠
2. 在 Description 区标题旁点击 "+"（展开）图标

预期:
1. 卡片详情打开，描述已隐藏
2. 描述内容展开显示

### 切换其他可折叠区域 [替代]
步骤:
1. 在卡片详情中，依次点击 Tasks、Attachments、Comments 区的 "-" 和 "+" 图标

预期:
1. 各区域依次折叠和展开，操作正常

### 无描述时切换 [边界]
步骤:
1. 打开无描述内容的卡片详情
2. 查看 Description 区

预期:
1. 卡片详情打开
2. Description 区可能不显示折叠图标，或显示为空状态提示

### 隐藏/展开卡片描述 [正向]
步骤:
1. 执行 隐藏/展开卡片描述 操作

预期:
1. 隐藏/展开卡片描述 成功完成

### 通过其他入口操作 [替代]
步骤:
1. 通过菜单/快捷键等其他方式执行相同操作

预期:
1. 操作成功完成

### 无效输入 [负向]
步骤:
1. 输入无效数据
2. 提交

预期:
1. 提示输入无效

### 网络中断时操作 [边界]
步骤:
1. 断开网络
2. 执行操作

预期:
1. 提示网络异常
2. 操作未生效

### 未登录访问 [负向]
步骤:
1. 未登录状态下直接访问功能入口

预期:
1. 重定向到登录页

## 来源依据
- `docs/For_Users/card.md#Card options`: "you can hide certain elements (description, tasks, attachments, comments) by clicking on the `-` icon next to them. Click the `+` icon to show them again."
- `docs/For_Users/card.md#Card options`: 功能点来源

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 隐藏/展开卡片描述_正向 | for_users | 用户已登录并进入看板视图，卡片详情已打开，卡片包含描述内容。 用户已登录，已进入看板并存在卡片 | 1. 打开包含描述内容的卡片详情<br>2. 在 Description 区标题旁点击 "-"（折叠）图标<br>1. 打开卡片详情，Description 区已折叠<br>2. 在 Description 区标题旁点击 "+"（展开）图标<br>1. 在卡片详情中，依次点击 Tasks、Attachments、Comments 区的 "-" 和 "+" 图标<br>1. 执行 隐藏/展开卡片描述 操作<br>1. 通过菜单/快捷键等其他方式执行相同操作 | 1. 卡片详情打开，描述内容可见<br>2. 描述内容被折叠隐藏，只显示 Description 标题<br>1. 卡片详情打开，描述已隐藏<br>2. 描述内容展开显示<br>1. 各区域依次折叠和展开，操作正常<br>1. 隐藏/展开卡片描述 成功完成<br>1. 操作成功完成 | `docs/For_Users/card.md#Card options`: "you can hide certain elements (description, tasks, attachments, comments) by clicking on the `-` icon next to them. Click the `+` icon to show them again."<br>`docs/For_Users/card.md#Card options`: 功能点来源 |
| 隐藏/展开卡片描述_反向 | for_users | 用户已登录并进入看板视图，卡片详情已打开，卡片包含描述内容。 用户已登录，已进入看板并存在卡片 | 1. 打开无描述内容的卡片详情<br>2. 查看 Description 区<br>1. 输入无效数据<br>2. 提交<br>1. 断开网络<br>2. 执行操作<br>1. 未登录状态下直接访问功能入口 | 1. 卡片详情打开<br>2. Description 区可能不显示折叠图标，或显示为空状态提示<br>1. 提示输入无效<br>1. 提示网络异常<br>2. 操作未生效<br>1. 重定向到登录页 | `docs/For_Users/card.md#Card options`: "you can hide certain elements (description, tasks, attachments, comments) by clicking on the `-` icon next to them. Click the `+` icon to show them again."<br>`docs/For_Users/card.md#Card options`: 功能点来源 |
