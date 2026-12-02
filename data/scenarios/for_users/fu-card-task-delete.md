# 删除子任务
by: case_designer, case_prospector
功能点编码: fu-card-task-delete

## 关联功能
- 编码: fu-card-task-delete
- 模块: For Users
- 依赖前置功能点: fc-board-view, fu-list-create, fc-card-open-detail

## 前置条件
用户已登录，卡片详情弹窗已打开，且已有子任务存在
用户已登录，已打开卡片详情视图，且该卡片中至少存在一条子任务。

## 用例列表

### 删除单条子任务 [正向]
步骤:
1. 在卡片详情的 Tasks 区域，将鼠标悬停在目标子任务上。
2. 点击出现的省略号（ellipsis）图标。
3. 在弹出的菜单中选择 "delete task"。

预期:
1. 该子任务从 Tasks 列表中消失。
2. 若该子任务之前标记为完成，任务完成进度条相应更新。

### 删除唯一的子任务 [边界]
步骤:
1. 当卡片中只有一条子任务时，执行删除操作。

预期:
1. 子任务被删除，Tasks 区域恢复为无任务状态。
2. 任务完成进度条变为空（不显示或 0%）。

### 删除已分配成员和到期日的子任务 [边界]
步骤:
1. 删除一条已分配成员且设置了到期日的子任务。

预期:
1. 子任务被删除，其成员分配和到期日信息一并清除。

### 未保存进度时删除子任务 [负向]
步骤:
1. 用户正在编辑某子任务描述但未确认保存，此时尝试删除该子任务。

预期:
1. 系统提示保存中或自动取消编辑模式，删除操作按当前最新状态执行。

### 通过 ellipsis 菜单删除子任务 [正向]
步骤:
1. 在卡片详情的 Tasks 区域，悬停在某个子任务上
2. 点击出现的 ellipsis (三个点) 图标
3. 在弹出的菜单中选择 "Delete Task"
4. 确认删除（如有确认弹窗）

预期:
1. ellipsis 图标显示
2. 菜单弹出
3. Delete Task 选项存在
4. 子任务从列表中移除，任务计数减少

### 删除最后一个子任务 [边界]
步骤:
1. 删除 Tasks 列表中的最后一个子任务

预期:
1. 子任务列表变为空，任务计数显示为 0

### 无权限用户删除 [负向]
步骤:
1. 以只读权限用户身份尝试删除子任务

预期:
1. 无 Delete Task 选项或操作被拒绝

## 来源依据
- `docs/For_Users/card.md#Card options`: "To delete task, hover over it until `ellipsis` icon appears; click it and select `delete task`."
- `依据通用经验`: 删除唯一项、删除含关联数据的项、编辑中删除。
- `依据实测观察`: 子任务 ellipsis 菜单中包含 "Delete Task" 选项，点击后子任务被移除

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 删除子任务_正向 | for_users | 用户已登录，卡片详情弹窗已打开，且已有子任务存在 用户已登录，已打开卡片详情视图，且该卡片中至少存在一条子任务。 | 1. 在卡片详情的 Tasks 区域，将鼠标悬停在目标子任务上。<br>2. 点击出现的省略号（ellipsis）图标。<br>3. 在弹出的菜单中选择 "delete task"。<br>1. 在卡片详情的 Tasks 区域，悬停在某个子任务上<br>2. 点击出现的 ellipsis (三个点) 图标<br>3. 在弹出的菜单中选择 "Delete Task"<br>4. 确认删除（如有确认弹窗） | 1. 该子任务从 Tasks 列表中消失。<br>2. 若该子任务之前标记为完成，任务完成进度条相应更新。<br>1. ellipsis 图标显示<br>2. 菜单弹出<br>3. Delete Task 选项存在<br>4. 子任务从列表中移除，任务计数减少 | `docs/For_Users/card.md#Card options`: "To delete task, hover over it until `ellipsis` icon appears; click it and select `delete task`."<br>`依据通用经验`: 删除唯一项、删除含关联数据的项、编辑中删除。 |
| 删除子任务_反向 | for_users | 用户已登录，卡片详情弹窗已打开，且已有子任务存在 用户已登录，已打开卡片详情视图，且该卡片中至少存在一条子任务。 | 1. 当卡片中只有一条子任务时，执行删除操作。<br>1. 删除一条已分配成员且设置了到期日的子任务。<br>1. 用户正在编辑某子任务描述但未确认保存，此时尝试删除该子任务。<br>1. 删除 Tasks 列表中的最后一个子任务<br>1. 以只读权限用户身份尝试删除子任务 | 1. 子任务被删除，Tasks 区域恢复为无任务状态。<br>2. 任务完成进度条变为空（不显示或 0%）。<br>1. 子任务被删除，其成员分配和到期日信息一并清除。<br>1. 系统提示保存中或自动取消编辑模式，删除操作按当前最新状态执行。<br>1. 子任务列表变为空，任务计数显示为 0<br>1. 无 Delete Task 选项或操作被拒绝 | `docs/For_Users/card.md#Card options`: "To delete task, hover over it until `ellipsis` icon appears; click it and select `delete task`."<br>`依据通用经验`: 删除唯一项、删除含关联数据的项、编辑中删除。 |
