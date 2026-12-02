# 查看看板活动日志
by: case_designer, case_prospector
功能点编码: fc-board-menu-activity

## 关联功能
- 编码: fc-board-menu-activity
- 模块: board
- 依赖前置功能点: fc-board-view

## 前置条件
用户已登录并进入看板主界面，看板中存在历史活动记录。
用户已进入看板主界面且为看板成员。

## 用例列表

### 查看活动日志主流程 [正向]
步骤:
1. 点击看板标题旁的菜单或 "Edit Board"
2. 在下拉菜单中点击 "Check Activity"
3. 等待活动面板/弹窗加载

预期:
1. 活动日志面板正确弹出或展开
2. 面板内按时间倒序列出操作记录，包含操作人、动作、时间戳
3. 记录覆盖最近在该看板上的增删改操作

### 滚动加载更多历史活动 [替代]
步骤:
1. 打开活动日志面板
2. 向下滚动至底部触发加载

预期:
1. 加载并显示更早的历史活动记录
2. 若已无更多记录，显示"已加载全部"或停止加载

### 新看板无活动记录 [边界]
步骤:
1. 进入一个新创建、尚未有任何操作的看板
2. 点击 "Check Activity"

预期:
1. 活动日志面板打开
2. 显示"暂无活动"或空状态提示
3. 不报错

### 无权限用户查看活动日志 [负向]
步骤:
1. 以 Viewer 或 Commenter 权限进入看板
2. 尝试查找并点击 "Check Activity"

预期:
1. "Check Activity" 菜单项不可见或禁用
2. 若通过 URL 直接访问活动日志接口，返回 403 禁止访问

### 通过 Edit Board 菜单查看活动日志 [正向]
步骤:
1. 在看板主界面点击 "Edit Board" 按钮
2. 在弹出的菜单中点击 "Check Activity"

预期:
1. 弹出 "Rename Board" 菜单对话框
2. 页面跳转或弹窗显示 "Activity for <看板名>" 活动日志
3. 活动日志按时间倒序排列，显示创建者、操作类型、时间和操作对象

### 返回看板主界面 [替代]
步骤:
1. 已进入活动日志页面
2. 点击 "Back" 按钮

预期:
1. 活动日志页面关闭
2. 返回到看板主界面

### 查看包含多种操作类型的活动日志 [边界]
步骤:
1. 点击 "Edit Board" 按钮
2. 点击 "Check Activity"
3. 滚动浏览活动日志

预期:
1. 弹出活动日志页面
2. 活动日志包含 BOARD 类型（如创建看板）和 CARD 类型（如创建卡片）的记录
3. 每条记录显示操作人、操作时间、操作类型和操作对象链接

### 查看空活动日志 [负向]
步骤:
1. 进入一个新创建的、没有任何操作的看板
2. 点击 "Edit Board" 按钮
3. 点击 "Check Activity"

预期:
1. 弹出活动日志页面
2. 活动日志可能仅显示看板创建记录或显示为空

## 来源依据
- `docs/For_Users/board.md#Board additional options`: If you want to edit or delete your board, open the ellipsis menu in the sidebar.
- `依据通用经验`: 活动日志的滚动加载、空状态与权限异常
- `依据实测观察`: 实测观察到点击 "Edit Board" -> "Check Activity" 后显示活动日志页面，包含 "Activity for Learn 4ga Boards" 标题、"Back" 按钮、按时间排列的活动记录（BOARD 和 CARD 类型），每条记录显示操作人、时间、操作类型和操作对象。

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 查看看板活动日志_正向 | board | 用户已登录并进入看板主界面，看板中存在历史活动记录。 用户已进入看板主界面且为看板成员。 | 1. 点击看板标题旁的菜单或 "Edit Board"<br>2. 在下拉菜单中点击 "Check Activity"<br>3. 等待活动面板/弹窗加载<br>1. 打开活动日志面板<br>2. 向下滚动至底部触发加载<br>1. 在看板主界面点击 "Edit Board" 按钮<br>2. 在弹出的菜单中点击 "Check Activity"<br>1. 已进入活动日志页面<br>2. 点击 "Back" 按钮 | 1. 活动日志面板正确弹出或展开<br>2. 面板内按时间倒序列出操作记录，包含操作人、动作、时间戳<br>3. 记录覆盖最近在该看板上的增删改操作<br>1. 加载并显示更早的历史活动记录<br>2. 若已无更多记录，显示"已加载全部"或停止加载<br>1. 弹出 "Rename Board" 菜单对话框<br>2. 页面跳转或弹窗显示 "Activity for ＜看板名＞" 活动日志<br>3. 活动日志按时间倒序排列，显示创建者、操作类型、时间和操作对象<br>1. 活动日志页面关闭<br>2. 返回到看板主界面 | `docs/For_Users/board.md#Board additional options`: If you want to edit or delete your board, open the ellipsis menu in the sidebar.<br>`依据通用经验`: 活动日志的滚动加载、空状态与权限异常 |
| 查看看板活动日志_反向 | board | 用户已登录并进入看板主界面，看板中存在历史活动记录。 用户已进入看板主界面且为看板成员。 | 1. 进入一个新创建、尚未有任何操作的看板<br>2. 点击 "Check Activity"<br>1. 以 Viewer 或 Commenter 权限进入看板<br>2. 尝试查找并点击 "Check Activity"<br>1. 点击 "Edit Board" 按钮<br>2. 点击 "Check Activity"<br>3. 滚动浏览活动日志<br>1. 进入一个新创建的、没有任何操作的看板<br>2. 点击 "Edit Board" 按钮<br>3. 点击 "Check Activity" | 1. 活动日志面板打开<br>2. 显示"暂无活动"或空状态提示<br>3. 不报错<br>1. "Check Activity" 菜单项不可见或禁用<br>2. 若通过 URL 直接访问活动日志接口，返回 403 禁止访问<br>1. 弹出活动日志页面<br>2. 活动日志包含 BOARD 类型（如创建看板）和 CARD 类型（如创建卡片）的记录<br>3. 每条记录显示操作人、操作时间、操作类型和操作对象链接<br>1. 弹出活动日志页面<br>2. 活动日志可能仅显示看板创建记录或显示为空 | `docs/For_Users/board.md#Board additional options`: If you want to edit or delete your board, open the ellipsis menu in the sidebar.<br>`依据通用经验`: 活动日志的滚动加载、空状态与权限异常 |
