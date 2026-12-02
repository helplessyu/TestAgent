# 添加卡片评论
by: case_designer, case_prospector
功能点编码: fu-card-comment-add

## 关联功能
- 编码: fu-card-comment-add
- 模块: For Users
- 依赖前置功能点: fc-board-view, fu-list-create, fc-card-open-detail

## 前置条件
用户已登录且已进入卡片详情页
用户已登录且已进入某看板视图；当前卡片详情已打开；用户对该卡片具有评论权限（Commenter 及以上）。

## 用例列表

### 通过点击 Add comment 按钮添加评论 [正向]
步骤:
1. 在卡片详情 Comments 区域，点击输入框开始输入评论内容。
2. 输入评论文本。
3. 点击 "Add comment" 按钮提交。

预期:
1. Comments 区域显示文本输入框，支持富文本/ markdown 编辑。
2. 输入框接受评论内容。
3. 评论被成功提交，显示在 Comments 列表顶部或底部，带有用户名和时间戳。
4. 若用户订阅了该卡片通知，其他订阅者收到通知。

### 通过 Ctrl + Enter 快捷键添加评论 [替代]
步骤:
1. 在 Comments 区域输入框中输入评论内容。
2. 按下 `Ctrl` + `Enter` 组合键提交。

预期:
1. 快捷键触发评论提交。
2. 评论成功保存并显示在 Comments 列表中，效果与点击按钮一致。

### 添加包含 @mention 的评论 [边界]
步骤:
1. 在评论输入框中输入包含 `@username` 的内容（如 `@RARgames`）。
2. 提交评论。

预期:
1. 被提及的用户名在评论中高亮或链接化。
2. 被提及用户收到通知。

### 提交空评论 [负向]
步骤:
1. 在 Comments 区域不输入任何内容。
2. 点击 "Add comment" 按钮或按 `Ctrl` + `Enter`。

预期:
1. "Add comment" 按钮呈禁用状态（若输入为空）。
2. 或点击后提示 "Comment cannot be empty"，评论未被提交。

### 无评论权限用户尝试添加评论 [负向]
步骤:
1. 以 Viewer 角色登录（若无评论权限）。
2. 进入卡片详情，查看 Comments 区域。

预期:
1. Comments 区域的输入框不可见或呈禁用状态。
2. 无法添加评论。

### 添加文本评论 [正向]
步骤:
1. 在卡片详情页找到评论输入框
2. 输入评论内容
3. 点击发送或提交按钮

预期:
1. 评论内容输入成功
2. 评论出现在评论列表顶部或底部
3. 显示发布者信息和发布时间

### 添加富文本评论 [替代]
步骤:
1. 在评论框中使用富文本编辑器
2. 添加格式、链接、表情等
3. 提交评论

预期:
1. 富文本格式生效
2. 评论显示为富文本样式

### 添加空评论 [边界]
步骤:
1. 在评论框中不输入任何内容
2. 点击发送

预期:
1. 发送按钮置灰不可点击
2. 或提示评论内容不能为空

### 添加超长评论 [边界]
步骤:
1. 在评论框中输入超长文本
2. 提交

预期:
1. 评论保存成功，或提示超出长度限制
2. 超长文本被截断或阻止提交

## 来源依据
- `docs/For_Users/card.md#Card options`: "here you can add (start writing in the box and press `Ctrl` + `Enter` or `Add comment` button)"
- `docs/For_Users/card.md#Text editor`: "**Add mention** - type: to mention user use @(username), e.g. `@RARgames`"
- `docs/For_Users/board.md#Board permissions`: "Commenter: can view contents of the board and comment on the cards"
- `docs/For_Users/board.md#Card Details`: Card Details - Comments
- `依据实测观察`: 卡片详情页有评论输入框，支持添加评论

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 添加卡片评论_正向 | for_users | 用户已登录且已进入卡片详情页 用户已登录且已进入某看板视图；当前卡片详情已打开；用户对该卡片具有评论权限（Commenter 及以上）。 | 1. 在卡片详情 Comments 区域，点击输入框开始输入评论内容。<br>2. 输入评论文本。<br>3. 点击 "Add comment" 按钮提交。<br>1. 在 Comments 区域输入框中输入评论内容。<br>2. 按下 `Ctrl` + `Enter` 组合键提交。<br>1. 在卡片详情页找到评论输入框<br>2. 输入评论内容<br>3. 点击发送或提交按钮<br>1. 在评论框中使用富文本编辑器<br>2. 添加格式、链接、表情等<br>3. 提交评论 | 1. Comments 区域显示文本输入框，支持富文本/ markdown 编辑。<br>2. 输入框接受评论内容。<br>3. 评论被成功提交，显示在 Comments 列表顶部或底部，带有用户名和时间戳。<br>4. 若用户订阅了该卡片通知，其他订阅者收到通知。<br>1. 快捷键触发评论提交。<br>2. 评论成功保存并显示在 Comments 列表中，效果与点击按钮一致。<br>1. 评论内容输入成功<br>2. 评论出现在评论列表顶部或底部<br>3. 显示发布者信息和发布时间<br>1. 富文本格式生效<br>2. 评论显示为富文本样式 | `docs/For_Users/card.md#Card options`: "here you can add (start writing in the box and press `Ctrl` + `Enter` or `Add comment` button)"<br>`docs/For_Users/card.md#Text editor`: "**Add mention** - type: to mention user use @(username), e.g. `@RARgames`"<br>`docs/For_Users/board.md#Board permissions`: "Commenter: can view contents of the board and comment on the cards"<br>`docs/For_Users/board.md#Card Details`: Card Details - Comments |
| 添加卡片评论_反向 | for_users | 用户已登录且已进入卡片详情页 用户已登录且已进入某看板视图；当前卡片详情已打开；用户对该卡片具有评论权限（Commenter 及以上）。 | 1. 在评论输入框中输入包含 `@username` 的内容（如 `@RARgames`）。<br>2. 提交评论。<br>1. 在 Comments 区域不输入任何内容。<br>2. 点击 "Add comment" 按钮或按 `Ctrl` + `Enter`。<br>1. 以 Viewer 角色登录（若无评论权限）。<br>2. 进入卡片详情，查看 Comments 区域。<br>1. 在评论框中不输入任何内容<br>2. 点击发送<br>1. 在评论框中输入超长文本<br>2. 提交 | 1. 被提及的用户名在评论中高亮或链接化。<br>2. 被提及用户收到通知。<br>1. "Add comment" 按钮呈禁用状态（若输入为空）。<br>2. 或点击后提示 "Comment cannot be empty"，评论未被提交。<br>1. Comments 区域的输入框不可见或呈禁用状态。<br>2. 无法添加评论。<br>1. 发送按钮置灰不可点击<br>2. 或提示评论内容不能为空<br>1. 评论保存成功，或提示超出长度限制<br>2. 超长文本被截断或阻止提交 | `docs/For_Users/card.md#Card options`: "here you can add (start writing in the box and press `Ctrl` + `Enter` or `Add comment` button)"<br>`docs/For_Users/card.md#Text editor`: "**Add mention** - type: to mention user use @(username), e.g. `@RARgames`"<br>`docs/For_Users/board.md#Board permissions`: "Commenter: can view contents of the board and comment on the cards"<br>`docs/For_Users/board.md#Card Details`: Card Details - Comments |
