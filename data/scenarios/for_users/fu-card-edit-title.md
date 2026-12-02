# 编辑卡片标题
by: case_designer, case_prospector
功能点编码: fu-card-edit-title

## 关联功能
- 编码: fu-card-edit-title
- 模块: For Users
- 依赖前置功能点: fc-board-view, fu-list-create

## 前置条件
用户已登录并进入看板视图，目标卡片已存在。
用户已登录，已进入看板并存在卡片

## 用例列表

### 从卡片详情编辑标题 [正向]
步骤:
1. 打开卡片详情视图
2. 点击卡片顶部的标题文本
3. 在编辑框中输入新的标题
4. 按 Enter 键确认

预期:
1. 卡片详情打开
2. 标题进入可编辑状态
3. 新标题被输入
4. 标题更新，卡片详情和列表视图同步显示新标题

### 从卡片菜单编辑标题 [替代]
步骤:
1. 在看板视图中，悬停卡片并点击 ellipsis 图标
2. 在卡片菜单中选择 "Edit the name of the card"
3. 输入新的标题
4. 确认保存

预期:
1. 卡片菜单弹出
2. 标题编辑框出现
3. 新标题被输入
4. 标题更新，列表视图同步显示新标题

### 空标题保存 [边界]
步骤:
1. 打开卡片详情，点击标题进入编辑模式
2. 清空标题内容
3. 按 Enter 确认

预期:
1. 进入编辑模式
2. 内容为空
3. 系统提示标题不能为空，保存失败

### 超长标题 [边界]
步骤:
1. 进入标题编辑模式
2. 输入超过最大长度限制的标题
3. 按 Enter 确认

预期:
1. 进入编辑模式
2. 内容被输入
3. 系统提示标题过长，保存失败或标题被截断

### 未确认取消编辑 [负向]
步骤:
1. 进入标题编辑模式
2. 输入新标题
3. 按 Escape 或点击外部区域取消

预期:
1. 进入编辑模式
2. 内容被输入
3. 编辑模式关闭，标题恢复为原始内容

### 编辑卡片标题 [正向]
步骤:
1. 悬停卡片后点击 Edit Card 图标

预期:
1. 编辑卡片标题 成功完成

### 取消编辑 [替代]
步骤:
1. 进入编辑状态
2. 修改内容
3. 点击取消

预期:
1. 编辑状态退出
2. 内容保持原样

### 空内容保存 [边界]
步骤:
1. 清空所有内容
2. 点击保存

预期:
1. 提示内容不能为空或自动恢复默认值

### 超长内容 [边界]
步骤:
1. 输入超过限制长度的内容
2. 点击保存

预期:
1. 内容被截断或提示超出限制

## 来源依据
- `docs/For_Users/card.md#Card options`: "Title: you can click on it to change the cards title (`ENTER` to accept)"
- `docs/For_Users/card.md#Card menu`: "Edit the name of the card"
- `docs/For_Users/card.md#Card options`: 功能点来源

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 编辑卡片标题_正向 | for_users | 用户已登录并进入看板视图，目标卡片已存在。 用户已登录，已进入看板并存在卡片 | 1. 打开卡片详情视图<br>2. 点击卡片顶部的标题文本<br>3. 在编辑框中输入新的标题<br>4. 按 Enter 键确认<br>1. 在看板视图中，悬停卡片并点击 ellipsis 图标<br>2. 在卡片菜单中选择 "Edit the name of the card"<br>3. 输入新的标题<br>4. 确认保存<br>1. 悬停卡片后点击 Edit Card 图标<br>1. 进入编辑状态<br>2. 修改内容<br>3. 点击取消 | 1. 卡片详情打开<br>2. 标题进入可编辑状态<br>3. 新标题被输入<br>4. 标题更新，卡片详情和列表视图同步显示新标题<br>1. 卡片菜单弹出<br>2. 标题编辑框出现<br>3. 新标题被输入<br>4. 标题更新，列表视图同步显示新标题<br>1. 编辑卡片标题 成功完成<br>1. 编辑状态退出<br>2. 内容保持原样 | `docs/For_Users/card.md#Card options`: "Title: you can click on it to change the cards title (`ENTER` to accept)"<br>`docs/For_Users/card.md#Card menu`: "Edit the name of the card"<br>`docs/For_Users/card.md#Card options`: 功能点来源 |
| 编辑卡片标题_反向 | for_users | 用户已登录并进入看板视图，目标卡片已存在。 用户已登录，已进入看板并存在卡片 | 1. 打开卡片详情，点击标题进入编辑模式<br>2. 清空标题内容<br>3. 按 Enter 确认<br>1. 进入标题编辑模式<br>2. 输入超过最大长度限制的标题<br>3. 按 Enter 确认<br>1. 进入标题编辑模式<br>2. 输入新标题<br>3. 按 Escape 或点击外部区域取消<br>1. 清空所有内容<br>2. 点击保存<br>1. 输入超过限制长度的内容<br>2. 点击保存 | 1. 进入编辑模式<br>2. 内容为空<br>3. 系统提示标题不能为空，保存失败<br>1. 进入编辑模式<br>2. 内容被输入<br>3. 系统提示标题过长，保存失败或标题被截断<br>1. 进入编辑模式<br>2. 内容被输入<br>3. 编辑模式关闭，标题恢复为原始内容<br>1. 提示内容不能为空或自动恢复默认值<br>1. 内容被截断或提示超出限制 | `docs/For_Users/card.md#Card options`: "Title: you can click on it to change the cards title (`ENTER` to accept)"<br>`docs/For_Users/card.md#Card menu`: "Edit the name of the card"<br>`docs/For_Users/card.md#Card options`: 功能点来源 |
