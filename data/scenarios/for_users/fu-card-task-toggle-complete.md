# 标记/取消子任务完成
by: case_designer, case_prospector
功能点编码: fu-card-task-toggle-complete

## 关联功能
- 编码: fu-card-task-toggle-complete
- 模块: For Users
- 依赖前置功能点: fc-board-view, fu-list-create, fc-card-open-detail

## 前置条件
用户已登录，卡片详情弹窗已打开
用户已登录，已打开卡片详情视图，且卡片中存在至少一条未完成的子任务。

## 用例列表

### 标记子任务为完成 [正向]
步骤:
1. 在卡片详情的 Tasks 区域，点击某子任务描述左侧的方形复选框。

预期:
1. 该子任务变为完成状态（例如出现勾选标记、文字横线等视觉变化）。
2. 任务完成进度条更新，颜色由红色向绿色偏移。

### 取消子任务完成状态 [正向]
步骤:
1. 对已标记为完成的子任务，再次点击其左侧的复选框。

预期:
1. 该子任务恢复为未完成状态，勾选标记消失。
2. 任务完成进度条回退。

### 全部子任务标记完成后进度条状态 [边界]
步骤:
1. 将卡片中所有子任务逐一标记为完成。

预期:
1. 所有子任务均显示为完成。
2. 任务完成进度条达到 100% 并显示为绿色。

### 无子任务时尝试操作 [负向]
步骤:
1. 在卡片详情中查看 Tasks 区域，确认无子任务。

预期:
1. 复选框和操作入口不可见，无法执行标记/取消操作。

### 标记子任务完成 [正向]
步骤:
1. 在卡片详情的 Tasks 区域，点击未完成任务旁的 checkbox
2. 观察任务状态变化

预期:
1. Checkbox 变为 checked 状态
2. 任务文字出现删除线或变灰
3. 完成任务计数增加（如 1/4 变为 2/4），卡片封面上的任务进度同步更新

### 取消子任务完成状态 [正向] （来自 case_prospector）
步骤:
1. 点击已标记为完成的子任务旁的 checkbox（显示 "Mark as Not Done"）

预期:
1. Checkbox 恢复 unchecked
2. 任务文字恢复正常样式
3. 完成计数减少

### 批量标记所有子任务完成 [边界]
步骤:
1. 逐个点击所有未完成子任务的 checkbox 直到全部完成

预期:
1. 全部子任务变为完成状态
2. 卡片上任务计数显示为全部完成（如 4/4）

### 无权限用户标记完成 [负向]
步骤:
1. 以只读权限用户身份尝试点击 checkbox

预期:
1. Checkbox 不可交互或点击后无变化

## 来源依据
- `docs/For_Users/card.md#Card options`: To toggle the task complete, click the square next to the task description.
- `docs/For_Users/card.md#Card options`: A small line indicates the portion of tasks completed, ranging from red to green. It remains empty if there are no finished tasks or when there are no tasks added.
- `依据通用经验`: 无子任务时无操作入口。
- `docs/For_Users/card.md#Card options`: "Click the checkbox next to a task to mark it as done"
- `依据实测观察`: 实测中看到 "Mark as Done" / "Mark as Not Done" 动作，checkbox 状态切换即时生效，卡片封面显示 "1/4" 进度

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 标记/取消子任务完成_正向 | for_users | 用户已登录，卡片详情弹窗已打开 用户已登录，已打开卡片详情视图，且卡片中存在至少一条未完成的子任务。 | 1. 在卡片详情的 Tasks 区域，点击某子任务描述左侧的方形复选框。<br>1. 对已标记为完成的子任务，再次点击其左侧的复选框。<br>1. 在卡片详情的 Tasks 区域，点击未完成任务旁的 checkbox<br>2. 观察任务状态变化<br>1. 点击已标记为完成的子任务旁的 checkbox（显示 "Mark as Not Done"） | 1. 该子任务变为完成状态（例如出现勾选标记、文字横线等视觉变化）。<br>2. 任务完成进度条更新，颜色由红色向绿色偏移。<br>1. 该子任务恢复为未完成状态，勾选标记消失。<br>2. 任务完成进度条回退。<br>1. Checkbox 变为 checked 状态<br>2. 任务文字出现删除线或变灰<br>3. 完成任务计数增加（如 1/4 变为 2/4），卡片封面上的任务进度同步更新<br>1. Checkbox 恢复 unchecked<br>2. 任务文字恢复正常样式<br>3. 完成计数减少 | `docs/For_Users/card.md#Card options`: To toggle the task complete, click the square next to the task description.<br>`docs/For_Users/card.md#Card options`: A small line indicates the portion of tasks completed, ranging from red to green. It remains empty if there are no finished tasks or when there are no tasks added.<br>`docs/For_Users/card.md#Card options`: "Click the checkbox next to a task to mark it as done"<br>`依据通用经验`: 无子任务时无操作入口。 |
| 标记/取消子任务完成_反向 | for_users | 用户已登录，卡片详情弹窗已打开 用户已登录，已打开卡片详情视图，且卡片中存在至少一条未完成的子任务。 | 1. 将卡片中所有子任务逐一标记为完成。<br>1. 在卡片详情中查看 Tasks 区域，确认无子任务。<br>1. 逐个点击所有未完成子任务的 checkbox 直到全部完成<br>1. 以只读权限用户身份尝试点击 checkbox | 1. 所有子任务均显示为完成。<br>2. 任务完成进度条达到 100% 并显示为绿色。<br>1. 复选框和操作入口不可见，无法执行标记/取消操作。<br>1. 全部子任务变为完成状态<br>2. 卡片上任务计数显示为全部完成（如 4/4）<br>1. Checkbox 不可交互或点击后无变化 | `docs/For_Users/card.md#Card options`: To toggle the task complete, click the square next to the task description.<br>`docs/For_Users/card.md#Card options`: A small line indicates the portion of tasks completed, ranging from red to green. It remains empty if there are no finished tasks or when there are no tasks added.<br>`docs/For_Users/card.md#Card options`: "Click the checkbox next to a task to mark it as done"<br>`依据通用经验`: 无子任务时无操作入口。 |
