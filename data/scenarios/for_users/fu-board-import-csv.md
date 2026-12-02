# 从 CSV 导入看板数据
by: case_designer, case_prospector
功能点编码: fu-board-import-csv

## 关联功能
- 编码: fu-board-import-csv
- 模块: For Users
- 依赖前置功能点: fc-account-local-login, fu-project-create

## 前置条件
用户已登录且已创建/加入至少一个项目，当前用户具有管理员权限或项目创建权限；已准备好符合格式的 .csv 文件。
用户已登录且已加入项目，拥有有效的CSV文件

## 用例列表

### 正常导入 CSV 创建看板 [正向]
步骤:
1. 点击 "+Add Board" 按钮打开创建窗口。
2. 在看板名称输入框中填写名称。
3. 选择从 CSV 导入选项。
4. 点击上传区域或 Choose File，选择本地 .csv 文件。
5. 点击创建/导入按钮。

预期:
1. 创建窗口展示导入选项（4ga Boards .csv 格式）。
2. 文件选择器仅接受 .csv 类型文件。
3. 上传成功后，系统解析 CSV 内容，按文件中的列表和卡片结构创建看板。
4. 新看板在当前项目中生成，侧栏同步显示。

### 导入空 CSV 文件 [边界]
步骤:
1. 在创建窗口选择 CSV 导入。
2. 选择一个仅有表头或完全为空的 .csv 文件。
3. 点击导入。

预期:
1. 系统提示文件内容为空或无效，或成功创建空看板（依系统实现而定）。
2. 不会报错崩溃。

### 导入格式错误的 CSV [负向]
步骤:
1. 在创建窗口选择 CSV 导入。
2. 选择一个格式不符合 4ga Boards 要求的 .csv 文件（如列名错误、编码异常）。
3. 点击导入。

预期:
1. 系统识别文件格式异常，提示 "Invalid CSV format" 或类似错误信息。
2. 不创建看板或创建空看板，不破坏现有数据。

### 导入过大 CSV 文件 [负向]
步骤:
1. 准备一个远大于系统限制的 .csv 文件（如超过 50MB）。
2. 尝试导入。

预期:
1. 系统在上传阶段提示文件过大，拒绝上传。
2. 或上传后提示超出处理限制，导入终止。

### 导入有效CSV文件 [正向]
步骤:
1. 在菜单中选择 "Import Board" 或导入选项
2. 点击上传区域选择CSV文件
3. 确认导入设置（如列映射）
4. 提交导入

预期:
1. 弹出导入对话框，含文件上传区域
2. 文件上传成功，预览数据
3. 看板根据CSV数据创建，卡片正确生成

### 导入格式错误的CSV [边界]
步骤:
1. 选择非CSV格式的文件（如 .txt, .jpg）
2. 尝试上传

预期:
1. 系统提示文件格式不支持
2. 拒绝上传非CSV文件

### 导入空CSV文件 [边界]
步骤:
1. 创建仅包含表头或完全为空的CSV文件
2. 尝试导入

预期:
1. 系统提示文件为空或无有效数据
2. 导入失败或创建空看板

### 导入包含无效数据的CSV [负向]
步骤:
1. 准备包含超长字段、特殊字符或格式错误的CSV
2. 尝试导入

预期:
1. 系统跳过无效行或提示数据校验失败
2. 有效数据导入成功，无效数据被拒绝

## 来源依据
- `docs/For_Users/board.md#Creating a new board`: "import your data from 4ga Boards (in .csv file format)"
- `docs/For_Users/board.md#Board additional options`: Board additional options - Import Board
- `依据实测观察`: 菜单中包含导入选项，支持通过CSV文件创建看板

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 从 CSV 导入看板数据_正向 | for_users | 用户已登录且已创建/加入至少一个项目，当前用户具有管理员权限或项目创建权限；已准备好符合格式的 .csv 文件。 用户已登录且已加入项目，拥有有效的CSV文件 | 1. 点击 "+Add Board" 按钮打开创建窗口。<br>2. 在看板名称输入框中填写名称。<br>3. 选择从 CSV 导入选项。<br>4. 点击上传区域或 Choose File，选择本地 .csv 文件。<br>5. 点击创建/导入按钮。<br>1. 在菜单中选择 "Import Board" 或导入选项<br>2. 点击上传区域选择CSV文件<br>3. 确认导入设置（如列映射）<br>4. 提交导入 | 1. 创建窗口展示导入选项（4ga Boards .csv 格式）。<br>2. 文件选择器仅接受 .csv 类型文件。<br>3. 上传成功后，系统解析 CSV 内容，按文件中的列表和卡片结构创建看板。<br>4. 新看板在当前项目中生成，侧栏同步显示。<br>1. 弹出导入对话框，含文件上传区域<br>2. 文件上传成功，预览数据<br>3. 看板根据CSV数据创建，卡片正确生成 | `docs/For_Users/board.md#Creating a new board`: "import your data from 4ga Boards (in .csv file format)"<br>`docs/For_Users/board.md#Board additional options`: Board additional options - Import Board |
| 从 CSV 导入看板数据_反向 | for_users | 用户已登录且已创建/加入至少一个项目，当前用户具有管理员权限或项目创建权限；已准备好符合格式的 .csv 文件。 用户已登录且已加入项目，拥有有效的CSV文件 | 1. 在创建窗口选择 CSV 导入。<br>2. 选择一个仅有表头或完全为空的 .csv 文件。<br>3. 点击导入。<br>1. 在创建窗口选择 CSV 导入。<br>2. 选择一个格式不符合 4ga Boards 要求的 .csv 文件（如列名错误、编码异常）。<br>3. 点击导入。<br>1. 准备一个远大于系统限制的 .csv 文件（如超过 50MB）。<br>2. 尝试导入。<br>1. 选择非CSV格式的文件（如 .txt, .jpg）<br>2. 尝试上传<br>1. 创建仅包含表头或完全为空的CSV文件<br>2. 尝试导入<br>1. 准备包含超长字段、特殊字符或格式错误的CSV<br>2. 尝试导入 | 1. 系统提示文件内容为空或无效，或成功创建空看板（依系统实现而定）。<br>2. 不会报错崩溃。<br>1. 系统识别文件格式异常，提示 "Invalid CSV format" 或类似错误信息。<br>2. 不创建看板或创建空看板，不破坏现有数据。<br>1. 系统在上传阶段提示文件过大，拒绝上传。<br>2. 或上传后提示超出处理限制，导入终止。<br>1. 系统提示文件格式不支持<br>2. 拒绝上传非CSV文件<br>1. 系统提示文件为空或无有效数据<br>2. 导入失败或创建空看板<br>1. 系统跳过无效行或提示数据校验失败<br>2. 有效数据导入成功，无效数据被拒绝 | `docs/For_Users/board.md#Creating a new board`: "import your data from 4ga Boards (in .csv file format)"<br>`docs/For_Users/board.md#Board additional options`: Board additional options - Import Board |
