# 打开卡片详情视图
by: case_designer, case_prospector
功能点编码: fu-card-open-detail

## 关联功能
- 编码: fu-card-open-detail
- 模块: For Users
- 依赖前置功能点: fc-board-view, fu-list-create

## 前置条件
用户已登录并进入看板视图，目标卡片已存在。
用户已登录，已进入看板并存在卡片

## 用例列表

### 点击卡片打开详情视图 [正向]
步骤:
1. 在看板视图中，找到目标卡片
2. 点击卡片主体（非操作图标区域）

预期:
1. 看板视图正常显示
2. 卡片详情视图在屏幕右侧打开，显示卡片的所有信息和选项

### 创建卡片时按 Ctrl+Enter 打开 [替代]
步骤:
1. 点击列表底部 "+ Add Card"
2. 输入卡片标题
3. 按 Ctrl + Enter

预期:
1. 输入框出现
2. 标题被输入
3. 卡片被创建，同时卡片详情视图自动在右侧打开

### 快速连续点击多张卡片 [边界]
步骤:
1. 在看板视图中，快速连续点击不同的卡片

预期:
1. 每次点击后，卡片详情视图切换到新选中的卡片内容，无崩溃或加载错误

### 卡片被删除后尝试打开 [负向]
步骤:
1. 在其他会话中删除某卡片
2. 在当前会话中点击该卡片（页面未刷新）

预期:
1. 卡片在其他会话中被删除
2. 系统提示卡片不存在或已被删除

### 打开卡片详情视图 [正向]
步骤:
1. 执行 打开卡片详情视图 操作

预期:
1. 打开卡片详情视图 成功完成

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
- `docs/For_Users/card.md#Card View overview`: "When you click on the card, the card view will show up at the right side of your screen. Why not on the centre? The unique feature of 4ga Boards is that you can manipulate the lists and boards while the card view is open."
- `docs/For_Users/card.md#Creating, moving and deleting cards`: "press `Ctrl` + `Enter` combination to create the card and immidiately open it"
- `docs/For_Users/card.md#Card View overview`: 功能点来源

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 打开卡片详情视图_正向 | for_users | 用户已登录并进入看板视图，目标卡片已存在。 用户已登录，已进入看板并存在卡片 | 1. 在看板视图中，找到目标卡片<br>2. 点击卡片主体（非操作图标区域）<br>1. 点击列表底部 "+ Add Card"<br>2. 输入卡片标题<br>3. 按 Ctrl + Enter<br>1. 执行 打开卡片详情视图 操作<br>1. 通过菜单/快捷键等其他方式执行相同操作 | 1. 看板视图正常显示<br>2. 卡片详情视图在屏幕右侧打开，显示卡片的所有信息和选项<br>1. 输入框出现<br>2. 标题被输入<br>3. 卡片被创建，同时卡片详情视图自动在右侧打开<br>1. 打开卡片详情视图 成功完成<br>1. 操作成功完成 | `docs/For_Users/card.md#Card View overview`: "When you click on the card, the card view will show up at the right side of your screen. Why not on the centre? The unique feature of 4ga Boards is that you can manipulate the lists and boards while the card view is open."<br>`docs/For_Users/card.md#Creating, moving and deleting cards`: "press `Ctrl` + `Enter` combination to create the card and immidiately open it"<br>`docs/For_Users/card.md#Card View overview`: 功能点来源 |
| 打开卡片详情视图_反向 | for_users | 用户已登录并进入看板视图，目标卡片已存在。 用户已登录，已进入看板并存在卡片 | 1. 在看板视图中，快速连续点击不同的卡片<br>1. 在其他会话中删除某卡片<br>2. 在当前会话中点击该卡片（页面未刷新）<br>1. 输入无效数据<br>2. 提交<br>1. 断开网络<br>2. 执行操作<br>1. 未登录状态下直接访问功能入口 | 1. 每次点击后，卡片详情视图切换到新选中的卡片内容，无崩溃或加载错误<br>1. 卡片在其他会话中被删除<br>2. 系统提示卡片不存在或已被删除<br>1. 提示输入无效<br>1. 提示网络异常<br>2. 操作未生效<br>1. 重定向到登录页 | `docs/For_Users/card.md#Card View overview`: "When you click on the card, the card view will show up at the right side of your screen. Why not on the centre? The unique feature of 4ga Boards is that you can manipulate the lists and boards while the card view is open."<br>`docs/For_Users/card.md#Creating, moving and deleting cards`: "press `Ctrl` + `Enter` combination to create the card and immidiately open it"<br>`docs/For_Users/card.md#Card View overview`: 功能点来源 |
