# 添加子任务
by: case_designer, case_prospector
功能点编码: fu-card-task-add

## 关联功能
- 编码: fu-card-task-add
- 模块: For Users
- 依赖前置功能点: fc-board-view, fu-list-create, fc-card-open-detail

## 前置条件
用户已登录，卡片详情弹窗已打开，且卡片有 Tasks 区域
用户已登录，已打开目标卡片的详情视图（Card View）。

## 用例列表

### 通过 Add Task 按钮添加子任务 [正向]
步骤:
1. 在卡片详情的 Tasks 区域，点击 "Add Task" 按钮。
2. 输入子任务描述（例如："Review documentation"）。
3. 按 Enter 或点击保存。

预期:
1. 新子任务出现在 Tasks 列表中，初始状态为未完成。
2. 任务完成进度条未变化（仍为 0%）。

### 通过 + 图标添加子任务 [替代]
步骤:
1. 在卡片详情的 Tasks 区域，点击 "+" 图标。
2. 输入子任务描述后确认。

预期:
1. 新子任务成功添加到列表中。

### 连续添加多条子任务 [正向]
步骤:
1. 在 Tasks 区域依次添加 3 条不同描述的子任务。

预期:
1. 3 条子任务均按添加顺序显示在列表中。
2. 每条子任务状态均为未完成。

### 添加空描述子任务 [边界]
步骤:
1. 在添加子任务的输入框中不输入任何内容，直接按 Enter。

预期:
1. 系统拒绝创建空子任务，不新增列表项，或显示提示要求输入内容。

### 添加超长描述的子任务 [边界]
步骤:
1. 在子任务输入框中输入超过 500 字符的描述。

预期:
1. 系统限制输入长度或正常保存但截断显示，具体行为以系统实现为准（需确认上限）。

### 未登录用户尝试添加子任务 [负向]
步骤:
1. 未登录用户尝试直接访问卡片详情页并添加子任务。

预期:
1. 系统重定向到登录页面或提示权限不足，子任务未添加。

### 使用 Add Task 按钮添加子任务 [正向]
步骤:
1. 在卡片详情的 Tasks 区域，点击 "Add Task" 按钮
2. 在出现的输入框中输入子任务名称 "New Subtask"
3. 按 Enter 或点击确认保存

预期:
1. 出现子任务名称输入框
2. 子任务名称显示在输入框中
3. 新的子任务出现在 Tasks 列表中，任务计数增加

### 点击 Plus 图标添加子任务 [替代]
步骤:
1. 在 Tasks 区域标题旁点击 Plus 图标
2. 输入子任务名称并确认

预期:
1. 同样出现子任务输入框
2. 新子任务成功添加到列表

### 添加超长名称子任务 [边界]
步骤:
1. 点击 Add Task 按钮
2. 输入超过 200 个字符的子任务名称
3. 按 Enter 确认

预期:
1. 输入框接受超长文本输入
2. 系统可能截断或给出提示（需观察实际行为）

### 添加空名称子任务 [负向]
步骤:
1. 点击 Add Task 按钮
2. 不输入任何内容直接按 Enter

预期:
1. 系统拒绝保存空名称子任务，子任务未被添加

## 来源依据
- `docs/For_Users/card.md#Card options`: "Tasks: In this section you can add/edit tasks in your card or mark them complete... To add tasks, click the `+` icon or `Add Task` button."
- `依据通用经验`: 空值、超长输入、未登录访问。
- `docs/For_Users/card.md#Card options`: "Add new task by clicking the Add Task button or the Plus icon"
- `依据实测观察`: Tasks 区域显示 "Add Task" 按钮和 Plus 图标，点击后出现输入框

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 添加子任务_正向 | for_users | 用户已登录，卡片详情弹窗已打开，且卡片有 Tasks 区域 用户已登录，已打开目标卡片的详情视图（Card View）。 | 1. 在卡片详情的 Tasks 区域，点击 "Add Task" 按钮。<br>2. 输入子任务描述（例如："Review documentation"）。<br>3. 按 Enter 或点击保存。<br>1. 在卡片详情的 Tasks 区域，点击 "+" 图标。<br>2. 输入子任务描述后确认。<br>1. 在 Tasks 区域依次添加 3 条不同描述的子任务。<br>1. 在卡片详情的 Tasks 区域，点击 "Add Task" 按钮<br>2. 在出现的输入框中输入子任务名称 "New Subtask"<br>3. 按 Enter 或点击确认保存<br>1. 在 Tasks 区域标题旁点击 Plus 图标<br>2. 输入子任务名称并确认 | 1. 新子任务出现在 Tasks 列表中，初始状态为未完成。<br>2. 任务完成进度条未变化（仍为 0%）。<br>1. 新子任务成功添加到列表中。<br>1. 3 条子任务均按添加顺序显示在列表中。<br>2. 每条子任务状态均为未完成。<br>1. 出现子任务名称输入框<br>2. 子任务名称显示在输入框中<br>3. 新的子任务出现在 Tasks 列表中，任务计数增加<br>1. 同样出现子任务输入框<br>2. 新子任务成功添加到列表 | `docs/For_Users/card.md#Card options`: "Tasks: In this section you can add/edit tasks in your card or mark them complete... To add tasks, click the `+` icon or `Add Task` button."<br>`docs/For_Users/card.md#Card options`: "Add new task by clicking the Add Task button or the Plus icon"<br>`依据通用经验`: 空值、超长输入、未登录访问。 |
| 添加子任务_反向 | for_users | 用户已登录，卡片详情弹窗已打开，且卡片有 Tasks 区域 用户已登录，已打开目标卡片的详情视图（Card View）。 | 1. 在添加子任务的输入框中不输入任何内容，直接按 Enter。<br>1. 在子任务输入框中输入超过 500 字符的描述。<br>1. 未登录用户尝试直接访问卡片详情页并添加子任务。<br>1. 点击 Add Task 按钮<br>2. 输入超过 200 个字符的子任务名称<br>3. 按 Enter 确认<br>1. 点击 Add Task 按钮<br>2. 不输入任何内容直接按 Enter | 1. 系统拒绝创建空子任务，不新增列表项，或显示提示要求输入内容。<br>1. 系统限制输入长度或正常保存但截断显示，具体行为以系统实现为准（需确认上限）。<br>1. 系统重定向到登录页面或提示权限不足，子任务未添加。<br>1. 输入框接受超长文本输入<br>2. 系统可能截断或给出提示（需观察实际行为）<br>1. 系统拒绝保存空名称子任务，子任务未被添加 | `docs/For_Users/card.md#Card options`: "Tasks: In this section you can add/edit tasks in your card or mark them complete... To add tasks, click the `+` icon or `Add Task` button."<br>`docs/For_Users/card.md#Card options`: "Add new task by clicking the Add Task button or the Plus icon"<br>`依据通用经验`: 空值、超长输入、未登录访问。 |
