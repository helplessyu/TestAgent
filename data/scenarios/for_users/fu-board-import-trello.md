# 从 Trello 导入看板数据
by: case_designer, case_prospector
功能点编码: fu-board-import-trello

## 关联功能
- 编码: fu-board-import-trello
- 模块: For Users
- 依赖前置功能点: fc-account-local-login, fu-project-create

## 前置条件
用户已登录且已创建/加入至少一个项目，当前用户具有管理员权限或项目创建权限；已准备好从 Trello 导出的 .json 文件。
用户已登录，且持有有效的 Trello 导出 JSON 文件

## 用例列表

### 正常导入 Trello JSON 创建看板 [正向]
步骤:
1. 点击 "+Add Board" 按钮打开创建窗口。
2. 在看板名称输入框中填写名称。
3. 选择从 Trello 导入选项。
4. 点击上传区域或 Choose File，选择本地 .json 文件。
5. 点击创建/导入按钮。

预期:
1. 创建窗口展示 Trello 导入选项（supporting .json file format）。
2. 文件选择器仅接受 .json 类型文件。
3. 上传成功后，系统解析 Trello JSON 内容，按其中的列表（lists）和卡片（cards）结构创建看板。
4. 新看板在当前项目中生成，侧栏同步显示，卡片标签、成员等尽可能迁移。

### 导入空 JSON 文件 [边界]
步骤:
1. 在创建窗口选择 Trello 导入。
2. 选择一个空的或仅有 `{}` 的 .json 文件。
3. 点击导入。

预期:
1. 系统提示文件内容为空或无效，或成功创建空看板（依系统实现而定）。
2. 不会报错崩溃。

### 导入非 JSON 格式文件 [负向]
步骤:
1. 在创建窗口选择 Trello 导入。
2. 选择一个非 .json 文件（如 .txt, .csv, .xlsx）。
3. 点击导入。

预期:
1. 系统在前端或后端校验文件类型，提示 "Only .json files are supported" 或类似信息。
2. 不创建看板，不上传文件。

### 导入格式错误的 Trello JSON [负向]
步骤:
1. 准备一个结构不合法或字段缺失的 .json 文件（如缺少 lists/cards 数组）。
2. 尝试导入。

预期:
1. 系统解析失败，提示 "Invalid Trello JSON format" 或类似错误。
2. 不创建看板或创建空看板。

### 从 Trello JSON 文件导入看板 [正向]
步骤:
1. 在看板侧边栏点击 "Add Board"
2. 点击 Import 按钮
3. 选择 "From Trello"
4. 在文件选择器中选择有效的 Trello JSON 导出文件
5. 确认导入

预期:
1. 文件选择器关闭，系统解析 JSON 并创建新看板
2. 新看板包含原 Trello 看板的列表和卡片结构

### 通过 4ga Boards 导入 [替代]
步骤:
1. 打开 Add Board 对话框
2. 点击 Import
3. 选择 "From 4ga Boards"
4. 选择 4ga Boards 导出的文件

预期:
1. 成功导入看板数据

### 导入非 JSON 文件 [负向]
步骤:
1. 选择 "From Trello"
2. 在文件选择器中选择非 JSON 文件（如 .txt 或 .jpg）

预期:
1. 系统拒绝导入，提示文件格式不正确

### 导入损坏的 JSON 文件 [负向]
步骤:
1. 选择 "From Trello"
2. 选择内容损坏或不完整的 JSON 文件

预期:
1. 系统解析失败，提示文件内容无效或格式错误

## 来源依据
- `docs/For_Users/board.md#Creating a new board`: "import your data... from Trello (supporting .json file format)"
- `docs/For_Users/board.md#Creating a new board`: 涉及创建新看板的入口
- `依据实测观察`: Add Board → Import → From Trello 触发文件选择器，支持上传 JSON 文件

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 从 Trello 导入看板数据_正向 | for_users | 用户已登录且已创建/加入至少一个项目，当前用户具有管理员权限或项目创建权限；已准备好从 Trello 导出的 .json 文件。 用户已登录，且持有有效的 Trello 导出 JSON 文件 | 1. 点击 "+Add Board" 按钮打开创建窗口。<br>2. 在看板名称输入框中填写名称。<br>3. 选择从 Trello 导入选项。<br>4. 点击上传区域或 Choose File，选择本地 .json 文件。<br>5. 点击创建/导入按钮。<br>1. 在看板侧边栏点击 "Add Board"<br>2. 点击 Import 按钮<br>3. 选择 "From Trello"<br>4. 在文件选择器中选择有效的 Trello JSON 导出文件<br>5. 确认导入<br>1. 打开 Add Board 对话框<br>2. 点击 Import<br>3. 选择 "From 4ga Boards"<br>4. 选择 4ga Boards 导出的文件 | 1. 创建窗口展示 Trello 导入选项（supporting .json file format）。<br>2. 文件选择器仅接受 .json 类型文件。<br>3. 上传成功后，系统解析 Trello JSON 内容，按其中的列表（lists）和卡片（cards）结构创建看板。<br>4. 新看板在当前项目中生成，侧栏同步显示，卡片标签、成员等尽可能迁移。<br>1. 文件选择器关闭，系统解析 JSON 并创建新看板<br>2. 新看板包含原 Trello 看板的列表和卡片结构<br>1. 成功导入看板数据 | `docs/For_Users/board.md#Creating a new board`: "import your data... from Trello (supporting .json file format)"<br>`docs/For_Users/board.md#Creating a new board`: 涉及创建新看板的入口 |
| 从 Trello 导入看板数据_反向 | for_users | 用户已登录且已创建/加入至少一个项目，当前用户具有管理员权限或项目创建权限；已准备好从 Trello 导出的 .json 文件。 用户已登录，且持有有效的 Trello 导出 JSON 文件 | 1. 在创建窗口选择 Trello 导入。<br>2. 选择一个空的或仅有 `{}` 的 .json 文件。<br>3. 点击导入。<br>1. 在创建窗口选择 Trello 导入。<br>2. 选择一个非 .json 文件（如 .txt, .csv, .xlsx）。<br>3. 点击导入。<br>1. 准备一个结构不合法或字段缺失的 .json 文件（如缺少 lists/cards 数组）。<br>2. 尝试导入。<br>1. 选择 "From Trello"<br>2. 在文件选择器中选择非 JSON 文件（如 .txt 或 .jpg）<br>1. 选择 "From Trello"<br>2. 选择内容损坏或不完整的 JSON 文件 | 1. 系统提示文件内容为空或无效，或成功创建空看板（依系统实现而定）。<br>2. 不会报错崩溃。<br>1. 系统在前端或后端校验文件类型，提示 "Only .json files are supported" 或类似信息。<br>2. 不创建看板，不上传文件。<br>1. 系统解析失败，提示 "Invalid Trello JSON format" 或类似错误。<br>2. 不创建看板或创建空看板。<br>1. 系统拒绝导入，提示文件格式不正确<br>1. 系统解析失败，提示文件内容无效或格式错误 | `docs/For_Users/board.md#Creating a new board`: "import your data... from Trello (supporting .json file format)"<br>`docs/For_Users/board.md#Creating a new board`: 涉及创建新看板的入口 |
