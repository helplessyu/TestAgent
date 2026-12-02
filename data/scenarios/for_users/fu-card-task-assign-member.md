# 为子任务分配成员
by: case_designer, case_prospector
功能点编码: fu-card-task-assign-member

## 关联功能
- 编码: fu-card-task-assign-member
- 模块: For Users
- 依赖前置功能点: fc-board-view, fu-list-create, fc-card-open-detail

## 前置条件
用户已登录，卡片详情弹窗已打开，且已有子任务存在
用户已登录，已打开卡片详情视图；该卡片所在看板已有可分配成员。

## 用例列表

### 为子任务分配成员 [正向]
步骤:
1. 在卡片详情的 Tasks 区域，找到目标子任务。
2. 将鼠标悬停在子任务上，点击出现的省略号（ellipsis）图标。
3. 选择 "Edit Members" 选项。
4. 在成员列表中，勾选一名已加入当前看板的成员。

预期:
1. 该成员名称或被分配标识出现在子任务右侧。
2. 子任务在卡片视图和看板视图（若任务展开）均显示已分配成员信息。

### 取消子任务成员分配 [正向]
步骤:
1. 在已分配成员的子任务上，点击省略号图标并选择 "Edit Members"。
2. 取消勾选已分配的成员。

预期:
1. 该子任务右侧不再显示成员信息。

### 为子任务分配看板未加入成员 [边界]
步骤:
1. 在 "Edit Members" 弹窗中查看可选成员列表。

预期:
1. 列表中仅显示已加入当前看板的成员；未加入成员不可见或不可选。

### 分配成员后看板中不可见成员尝试访问 [负向]
步骤:
1. 将子任务分配给成员 A 后，使用未加入该看板的成员 B 账户尝试访问该卡片。

预期:
1. 成员 B 无法查看卡片详情，因此看不到子任务及成员分配信息。

### 悬停任务后通过 ellipsis 菜单分配成员 [正向]
步骤:
1. 在卡片详情的 Tasks 区域，悬停在某个子任务上
2. 点击出现的 ellipsis (三个点) 图标
3. 在弹出的菜单中选择 "Add Members"
4. 从成员列表中选择一个用户

预期:
1. ellipsis 图标在悬停时可见
2. 弹出上下文菜单包含 Add Members 选项
3. 打开成员选择弹窗
4. 所选用户头像/名称显示在子任务旁

### 点击子任务旁成员图标直接分配 [替代]
步骤:
1. 点击已有子任务旁的成员/Due Date 图标
2. 选择成员并确认

预期:
1. 直接打开成员选择界面
2. 成员分配成功并显示在子任务上

### 分配给已移除成员 [边界]
步骤:
1. 尝试将子任务分配给已被从看板移除的成员

预期:
1. 该成员不在可选列表中，无法分配

### 无权限用户分配成员 [负向]
步骤:
1. 以只读权限用户身份尝试为子任务分配成员

预期:
1. 无 Add Members 选项或操作被拒绝

## 来源依据
- `docs/For_Users/card.md#Card options`: "Tasks can be assigned with a member or a due date: to do this click on the `ellipsis` icon and choose appriopriate option (\"Edit Due Date\" or \"Edit Members\"). This informations will be displayed at the right side of the appriopriate task."
- `docs/For_Users/card.md#Card options`: "Note that only members that are added to the current board can be assigned to the card."
- `依据通用经验`: 未加入看板的成员无法查看卡片内容。
- `docs/For_Users/card.md#Card options`: "Add member/due date to the task by hovering over the task, clicking the Ellipsis icon and selecting Add Members/Add Due Date"
- `依据实测观察`: 悬停子任务时显示 ellipsis 图标，菜单包含 Add Members 选项

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 为子任务分配成员_正向 | for_users | 用户已登录，卡片详情弹窗已打开，且已有子任务存在 用户已登录，已打开卡片详情视图；该卡片所在看板已有可分配成员。 | 1. 在卡片详情的 Tasks 区域，找到目标子任务。<br>2. 将鼠标悬停在子任务上，点击出现的省略号（ellipsis）图标。<br>3. 选择 "Edit Members" 选项。<br>4. 在成员列表中，勾选一名已加入当前看板的成员。<br>1. 在已分配成员的子任务上，点击省略号图标并选择 "Edit Members"。<br>2. 取消勾选已分配的成员。<br>1. 在卡片详情的 Tasks 区域，悬停在某个子任务上<br>2. 点击出现的 ellipsis (三个点) 图标<br>3. 在弹出的菜单中选择 "Add Members"<br>4. 从成员列表中选择一个用户<br>1. 点击已有子任务旁的成员/Due Date 图标<br>2. 选择成员并确认 | 1. 该成员名称或被分配标识出现在子任务右侧。<br>2. 子任务在卡片视图和看板视图（若任务展开）均显示已分配成员信息。<br>1. 该子任务右侧不再显示成员信息。<br>1. ellipsis 图标在悬停时可见<br>2. 弹出上下文菜单包含 Add Members 选项<br>3. 打开成员选择弹窗<br>4. 所选用户头像/名称显示在子任务旁<br>1. 直接打开成员选择界面<br>2. 成员分配成功并显示在子任务上 | `docs/For_Users/card.md#Card options`: "Tasks can be assigned with a member or a due date: to do this click on the `ellipsis` icon and choose appriopriate option (\"Edit Due Date\" or \"Edit Members\"). This informations will be displayed at the right side of the appriopriate task."<br>`docs/For_Users/card.md#Card options`: "Note that only members that are added to the current board can be assigned to the card."<br>`docs/For_Users/card.md#Card options`: "Add member/due date to the task by hovering over the task, clicking the Ellipsis icon and selecting Add Members/Add Due Date"<br>`依据通用经验`: 未加入看板的成员无法查看卡片内容。 |
| 为子任务分配成员_反向 | for_users | 用户已登录，卡片详情弹窗已打开，且已有子任务存在 用户已登录，已打开卡片详情视图；该卡片所在看板已有可分配成员。 | 1. 在 "Edit Members" 弹窗中查看可选成员列表。<br>1. 将子任务分配给成员 A 后，使用未加入该看板的成员 B 账户尝试访问该卡片。<br>1. 尝试将子任务分配给已被从看板移除的成员<br>1. 以只读权限用户身份尝试为子任务分配成员 | 1. 列表中仅显示已加入当前看板的成员；未加入成员不可见或不可选。<br>1. 成员 B 无法查看卡片详情，因此看不到子任务及成员分配信息。<br>1. 该成员不在可选列表中，无法分配<br>1. 无 Add Members 选项或操作被拒绝 | `docs/For_Users/card.md#Card options`: "Tasks can be assigned with a member or a due date: to do this click on the `ellipsis` icon and choose appriopriate option (\"Edit Due Date\" or \"Edit Members\"). This informations will be displayed at the right side of the appriopriate task."<br>`docs/For_Users/card.md#Card options`: "Note that only members that are added to the current board can be assigned to the card."<br>`docs/For_Users/card.md#Card options`: "Add member/due date to the task by hovering over the task, clicking the Ellipsis icon and selecting Add Members/Add Due Date"<br>`依据通用经验`: 未加入看板的成员无法查看卡片内容。 |
