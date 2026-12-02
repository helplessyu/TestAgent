# 将看板转换为模板
by: case_designer, case_prospector
功能点编码: fc-board-menu-to-template

## 关联功能
- 编码: fc-board-menu-to-template
- 模块: board
- 依赖前置功能点: fc-board-view

## 前置条件
用户已登录并已进入看板；用户在看板中的权限为 Project manager。
用户已登录并进入看板主界面，具有编辑看板的权限。

## 用例列表

### 将看板转换为模板 [正向]
步骤:
1. 点击看板菜单中的 "Convert to Template"
2. 在确认弹窗中点击确认
3. 等待系统处理

预期:
1. 弹窗提示转换后将可被用于创建新看板
2. 转换成功后，原看板变为模板类型（或生成一份模板副本）
3. 在创建新看板时可在模板列表中看到该模板
4. 原看板结构和数据被完整保存为模板内容

### 空看板转换为模板 [边界]
步骤:
1. 进入一张没有任何列表和卡片的空看板
2. 点击 "Convert to Template" 并确认

预期:
1. 系统允许转换
2. 生成的模板内容为空（仅保留看板名称/基本设置）
3. 使用该模板创建的新看板同样为空

### 非管理员尝试转换模板 [负向]
步骤:
1. 以 Editor/Commenter/Viewer 权限进入看板
2. 尝试查找并点击 "Convert to Template"

预期:
1. 菜单项不可见或处于禁用状态
2. 若通过接口直接调用，返回 403 禁止访问

### 重复转换已模板化的看板 [负向]
步骤:
1. 进入已经是模板的看板（或刚转换完成的看板）
2. 再次点击 "Convert to Template"

预期:
1. 系统提示"该看板已是模板"或模板转换按钮被隐藏
2. 不会产生重复的模板副本

### 将看板转换为模板 [正向] （来自 case_prospector）
步骤:
1. 在看板主界面点击 "Edit Board" 按钮
2. 在弹出的菜单中点击 "Convert to Template"
3. 在确认对话框中点击确认

预期:
1. 弹出 "Rename Board" 菜单对话框
2. 弹出确认对话框提示用户确认操作
3. 看板被转换为模板，可在创建新看板时复用

### 取消转换操作 [替代]
步骤:
1. 点击 "Edit Board" 按钮
2. 点击 "Convert to Template"
3. 在确认对话框中点击取消

预期:
1. 弹出菜单对话框
2. 弹出确认对话框
3. 取消操作后看板保持原状，未转换为模板

### 已转换为模板的看板再次转换 [边界]
步骤:
1. 看板已被转换为模板
2. 再次进入该看板
3. 点击 "Edit Board" 按钮
4. 尝试再次点击 "Convert to Template"

预期:
1. 弹出菜单对话框
2. "Convert to Template" 按钮可能显示为禁用或提示已转换
3. 系统给出相应提示

### 无权限转换看板 [负向]
步骤:
1. 以只读或评论者身份进入看板
2. 尝试点击 "Edit Board" 按钮

预期:
1. "Edit Board" 按钮不可见或禁用
2. 用户无法访问 "Convert to Template" 功能

## 来源依据
- `docs/For_Users/board.md#Creating a new board`: you can name your board, prefill the lists in the board with templates
- `docs/For_Users/board.md#Board permissions`: Project manager: manage boards and add members
- `依据通用经验`: 模板转换的重复操作及非管理员权限异常
- `依据实测观察`: 实测观察到在 "Edit Board" 菜单中存在 "Convert to Template" 选项，点击后可触发模板转换流程。

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 将看板转换为模板_正向 | board | 用户已登录并已进入看板；用户在看板中的权限为 Project manager。 用户已登录并进入看板主界面，具有编辑看板的权限。 | 1. 点击看板菜单中的 "Convert to Template"<br>2. 在确认弹窗中点击确认<br>3. 等待系统处理<br>1. 在看板主界面点击 "Edit Board" 按钮<br>2. 在弹出的菜单中点击 "Convert to Template"<br>3. 在确认对话框中点击确认<br>1. 点击 "Edit Board" 按钮<br>2. 点击 "Convert to Template"<br>3. 在确认对话框中点击取消 | 1. 弹窗提示转换后将可被用于创建新看板<br>2. 转换成功后，原看板变为模板类型（或生成一份模板副本）<br>3. 在创建新看板时可在模板列表中看到该模板<br>4. 原看板结构和数据被完整保存为模板内容<br>1. 弹出 "Rename Board" 菜单对话框<br>2. 弹出确认对话框提示用户确认操作<br>3. 看板被转换为模板，可在创建新看板时复用<br>1. 弹出菜单对话框<br>2. 弹出确认对话框<br>3. 取消操作后看板保持原状，未转换为模板 | `docs/For_Users/board.md#Creating a new board`: you can name your board, prefill the lists in the board with templates<br>`docs/For_Users/board.md#Board permissions`: Project manager: manage boards and add members<br>`依据通用经验`: 模板转换的重复操作及非管理员权限异常 |
| 将看板转换为模板_反向 | board | 用户已登录并已进入看板；用户在看板中的权限为 Project manager。 用户已登录并进入看板主界面，具有编辑看板的权限。 | 1. 进入一张没有任何列表和卡片的空看板<br>2. 点击 "Convert to Template" 并确认<br>1. 以 Editor/Commenter/Viewer 权限进入看板<br>2. 尝试查找并点击 "Convert to Template"<br>1. 进入已经是模板的看板（或刚转换完成的看板）<br>2. 再次点击 "Convert to Template"<br>1. 看板已被转换为模板<br>2. 再次进入该看板<br>3. 点击 "Edit Board" 按钮<br>4. 尝试再次点击 "Convert to Template"<br>1. 以只读或评论者身份进入看板<br>2. 尝试点击 "Edit Board" 按钮 | 1. 系统允许转换<br>2. 生成的模板内容为空（仅保留看板名称/基本设置）<br>3. 使用该模板创建的新看板同样为空<br>1. 菜单项不可见或处于禁用状态<br>2. 若通过接口直接调用，返回 403 禁止访问<br>1. 系统提示"该看板已是模板"或模板转换按钮被隐藏<br>2. 不会产生重复的模板副本<br>1. 弹出菜单对话框<br>2. "Convert to Template" 按钮可能显示为禁用或提示已转换<br>3. 系统给出相应提示<br>1. "Edit Board" 按钮不可见或禁用<br>2. 用户无法访问 "Convert to Template" 功能 | `docs/For_Users/board.md#Creating a new board`: you can name your board, prefill the lists in the board with templates<br>`docs/For_Users/board.md#Board permissions`: Project manager: manage boards and add members<br>`依据通用经验`: 模板转换的重复操作及非管理员权限异常 |
