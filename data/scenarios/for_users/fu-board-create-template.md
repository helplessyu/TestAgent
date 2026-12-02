# 使用模板创建看板
by: case_designer, case_prospector
功能点编码: fu-board-create-template

## 关联功能
- 编码: fu-board-create-template
- 模块: For Users
- 依赖前置功能点: fc-account-local-login, fu-project-create

## 前置条件
用户已登录且已创建/加入至少一个项目，当前用户具有管理员权限或项目创建权限。
用户已登录，且至少存在一个项目

## 用例列表

### 使用 Simple 模板创建看板 [正向]
步骤:
1. 点击 "+Add Board" 按钮打开创建窗口。
2. 在看板名称输入框中填写名称。
3. 选择 Simple 模板。
4. 点击创建/确认按钮。

预期:
1. 创建窗口展示模板选项，包含 Simple 和 Kanban 两种。
2. Simple 模板被选中。
3. 看板创建成功，自动预填充 Simple 模板默认的列表结构（如 To Do / Done 等）。

### 使用 Kanban 模板创建看板 [正向]
步骤:
1. 点击 "+Add Board" 按钮。
2. 填写看板名称。
3. 选择 Kanban 模板。
4. 点击创建。

预期:
1. Kanban 模板选项可见且可选。
2. Kanban 模板被选中。
3. 看板创建成功，自动预填充 Kanban 模板默认的列表结构（如 Backlog / In Progress / Review / Done）。

### 不选择模板直接创建空看板 [替代]
步骤:
1. 点击 "+Add Board"。
2. 填写名称，不选择任何模板。
3. 点击创建。

预期:
1. 模板区域无选中项。
2. 看板创建成功，初始不包含任何列表，进入空看板视图。

### 模板列表为空时创建 [边界]
步骤:
1. 点击 "+Add Board"。
2. 查看模板选项区域。

预期:
1. 若系统仅支持 Simple 和 Kanban 两种固定模板，则两者始终可见。
2. 若模板为动态加载，当无可选模板时，区域显示为空或提示 "No templates available"。

### 使用 Kanban 模板创建看板 [正向] （来自 case_prospector）
步骤:
1. 在看板侧边栏点击 "Add Board"
2. 在弹出的 Add Board 对话框中输入看板名称
3. 确认 Project 为当前项目
4. 点击 Template 下拉框，选择 "Kanban"
5. 点击 "Add Board" 按钮

预期:
1. 弹窗关闭，新看板被创建并自动打开
2. 看板中包含 Kanban 模板预设的列表结构（如 To Do、In Progress、Done）

### 使用 Empty 模板创建看板 [正向]
步骤:
1. 打开 Add Board 对话框
2. 输入看板名称
3. Template 选择 "Empty"
4. 点击 "Add Board"

预期:
1. 新看板创建成功
2. 看板中没有任何预设列表

### 通过 Manage Templates 管理模板 [替代]
步骤:
1. 打开 Add Board 对话框
2. 点击 Template 右侧的 "Manage Templates" 按钮

预期:
1. 进入模板管理页面或弹窗

### 不输入看板名称尝试创建 [边界]
步骤:
1. 打开 Add Board 对话框
2. 保持 Name 为空
3. 选择任意模板
4. 点击 "Add Board"

预期:
1. 系统阻止提交，提示名称不能为空
2. 看板未被创建

## 来源依据
- `docs/For_Users/board.md#Creating a new board`: "prefill the lists in the board with templates"
- `docs/For_Users/board.md#Creating a new board`: "Currently there are two available templates, simple:" ... "And kanban:"
- `docs/For_Users/board.md#Creating a new board`: "To create them, simply click the `+Add Board` button that is located at the bottom of the sidebar or at the top-right corner of the screen."
- `依据实测观察`: Add Board 弹窗包含 Template 下拉框，选项有 Empty、Kanban、Marketing Campaign、Personal、Simple、Software Development

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 使用模板创建看板_正向 | for_users | 用户已登录且已创建/加入至少一个项目，当前用户具有管理员权限或项目创建权限。 用户已登录，且至少存在一个项目 | 1. 点击 "+Add Board" 按钮打开创建窗口。<br>2. 在看板名称输入框中填写名称。<br>3. 选择 Simple 模板。<br>4. 点击创建/确认按钮。<br>1. 点击 "+Add Board" 按钮。<br>2. 填写看板名称。<br>3. 选择 Kanban 模板。<br>4. 点击创建。<br>1. 点击 "+Add Board"。<br>2. 填写名称，不选择任何模板。<br>3. 点击创建。<br>1. 在看板侧边栏点击 "Add Board"<br>2. 在弹出的 Add Board 对话框中输入看板名称<br>3. 确认 Project 为当前项目<br>4. 点击 Template 下拉框，选择 "Kanban"<br>5. 点击 "Add Board" 按钮<br>1. 打开 Add Board 对话框<br>2. 输入看板名称<br>3. Template 选择 "Empty"<br>4. 点击 "Add Board"<br>1. 打开 Add Board 对话框<br>2. 点击 Template 右侧的 "Manage Templates" 按钮 | 1. 创建窗口展示模板选项，包含 Simple 和 Kanban 两种。<br>2. Simple 模板被选中。<br>3. 看板创建成功，自动预填充 Simple 模板默认的列表结构（如 To Do / Done 等）。<br>1. Kanban 模板选项可见且可选。<br>2. Kanban 模板被选中。<br>3. 看板创建成功，自动预填充 Kanban 模板默认的列表结构（如 Backlog / In Progress / Review / Done）。<br>1. 模板区域无选中项。<br>2. 看板创建成功，初始不包含任何列表，进入空看板视图。<br>1. 弹窗关闭，新看板被创建并自动打开<br>2. 看板中包含 Kanban 模板预设的列表结构（如 To Do、In Progress、Done）<br>1. 新看板创建成功<br>2. 看板中没有任何预设列表<br>1. 进入模板管理页面或弹窗 | `docs/For_Users/board.md#Creating a new board`: "prefill the lists in the board with templates"<br>`docs/For_Users/board.md#Creating a new board`: "Currently there are two available templates, simple:" ... "And kanban:"<br>`docs/For_Users/board.md#Creating a new board`: "To create them, simply click the `+Add Board` button that is located at the bottom of the sidebar or at the top-right corner of the screen." |
| 使用模板创建看板_反向 | for_users | 用户已登录且已创建/加入至少一个项目，当前用户具有管理员权限或项目创建权限。 用户已登录，且至少存在一个项目 | 1. 点击 "+Add Board"。<br>2. 查看模板选项区域。<br>1. 打开 Add Board 对话框<br>2. 保持 Name 为空<br>3. 选择任意模板<br>4. 点击 "Add Board" | 1. 若系统仅支持 Simple 和 Kanban 两种固定模板，则两者始终可见。<br>2. 若模板为动态加载，当无可选模板时，区域显示为空或提示 "No templates available"。<br>1. 系统阻止提交，提示名称不能为空<br>2. 看板未被创建 | `docs/For_Users/board.md#Creating a new board`: "prefill the lists in the board with templates"<br>`docs/For_Users/board.md#Creating a new board`: "Currently there are two available templates, simple:" ... "And kanban:"<br>`docs/For_Users/board.md#Creating a new board`: "To create them, simply click the `+Add Board` button that is located at the bottom of the sidebar or at the top-right corner of the screen." |
