# 为子任务设置到期日
by: case_designer, case_prospector
功能点编码: fu-card-task-due-date

## 关联功能
- 编码: fu-card-task-due-date
- 模块: For Users
- 依赖前置功能点: fc-board-view, fu-list-create, fc-card-open-detail

## 前置条件
用户已登录，卡片详情弹窗已打开，且已有子任务存在
用户已登录，已打开卡片详情视图，且该卡片中至少存在一条子任务。

## 用例列表

### 为子任务设置未来到期日 [正向]
步骤:
1. 在卡片详情的 Tasks 区域，悬停目标子任务并点击 ellipsis 图标。
2. 选择 "Edit Due Date"。
3. 在日期选择器中选择未来的某一天。
4. 确认保存。

预期:
1. 到期日信息出现在子任务右侧。
2. 若到期日在两周以内，显示黄色；超过两周显示灰色；已过期显示红色。

### 为子任务修改到期日 [正向]
步骤:
1. 对已设置到期日的子任务，再次打开 "Edit Due Date"。
2. 选择另一个日期并确认。

预期:
1. 子任务右侧的到期日信息更新为新的日期。

### 为子任务设置过去日期 [边界]
步骤:
1. 在日期选择器中选择过去的某一天并保存。

预期:
1. 系统允许保存（若未限制），且到期日立即显示为红色（overdue）。

### 清除子任务到期日 [替代]
步骤:
1. 在 Edit Due Date 弹窗中点击清除/移除选项（若有）。

预期:
1. 子任务右侧的到期日信息消失。

### 未登录用户尝试设置到期日 [负向]
步骤:
1. 未登录用户尝试直接通过 URL 操作设置子任务到期日。

预期:
1. 系统拒绝操作，提示登录或权限不足。

### 通过 ellipsis 菜单添加到期日 [正向]
步骤:
1. 在卡片详情的 Tasks 区域，悬停在某个子任务上
2. 点击出现的 ellipsis 图标
3. 在弹出的菜单中选择 "Add Due Date"
4. 在日期选择器中选择日期和时间
5. 确认保存

预期:
1. ellipsis 图标在悬停时显示
2. 菜单包含 Add Due Date 选项
3. 日期/时间选择器打开
4. 所选日期时间显示在选择器中
5. 到期日显示在子任务旁

### 点击已有到期日编辑 [替代]
步骤:
1. 点击已设置到期日的子任务旁的日期显示
2. 修改日期并保存

预期:
1. 日期选择器打开
2. 新日期显示在子任务旁

### 设置过去日期 [边界]
步骤:
1. 为子任务选择一个过去的日期

预期:
1. 系统可能允许或给出警告（观察实际行为）

### 无效日期格式 [负向]
步骤:
1. 在日期输入中输入无效格式如 "abc"

预期:
1. 系统拒绝无效输入，不保存

## 来源依据
- `docs/For_Users/card.md#Card options`: "Tasks can be assigned with a member or a due date: to do this click on the `ellipsis` icon and choose appriopriate option (\"Edit Due Date\" or \"Edit Members\"). This informations will be displayed at the right side of the appriopriate task."
- `docs/For_Users/card.md#Card options`: "Due date: Here you can add (click on `+` icon)/edit (`pencil` icon) the due date for the card. If the due date is furhter than two weeks, it will appear grey; if it is in the range of two weeks - yellow; if overdue - red."
- `依据通用经验`: 未登录用户无权修改。
- `docs/For_Users/card.md#Card options`: "Add member/due date to the task by hovering over the task, clicking the Ellipsis icon and selecting Add Members/Add Due Date"
- `依据实测观察`: 实测中看到有子任务带有 "17.10.2024 18:00" 的到期日，可通过菜单管理

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 为子任务设置到期日_正向 | for_users | 用户已登录，卡片详情弹窗已打开，且已有子任务存在 用户已登录，已打开卡片详情视图，且该卡片中至少存在一条子任务。 | 1. 在卡片详情的 Tasks 区域，悬停目标子任务并点击 ellipsis 图标。<br>2. 选择 "Edit Due Date"。<br>3. 在日期选择器中选择未来的某一天。<br>4. 确认保存。<br>1. 对已设置到期日的子任务，再次打开 "Edit Due Date"。<br>2. 选择另一个日期并确认。<br>1. 在 Edit Due Date 弹窗中点击清除/移除选项（若有）。<br>1. 在卡片详情的 Tasks 区域，悬停在某个子任务上<br>2. 点击出现的 ellipsis 图标<br>3. 在弹出的菜单中选择 "Add Due Date"<br>4. 在日期选择器中选择日期和时间<br>5. 确认保存<br>1. 点击已设置到期日的子任务旁的日期显示<br>2. 修改日期并保存 | 1. 到期日信息出现在子任务右侧。<br>2. 若到期日在两周以内，显示黄色；超过两周显示灰色；已过期显示红色。<br>1. 子任务右侧的到期日信息更新为新的日期。<br>1. 子任务右侧的到期日信息消失。<br>1. ellipsis 图标在悬停时显示<br>2. 菜单包含 Add Due Date 选项<br>3. 日期/时间选择器打开<br>4. 所选日期时间显示在选择器中<br>5. 到期日显示在子任务旁<br>1. 日期选择器打开<br>2. 新日期显示在子任务旁 | `docs/For_Users/card.md#Card options`: "Tasks can be assigned with a member or a due date: to do this click on the `ellipsis` icon and choose appriopriate option (\"Edit Due Date\" or \"Edit Members\"). This informations will be displayed at the right side of the appriopriate task."<br>`docs/For_Users/card.md#Card options`: "Due date: Here you can add (click on `+` icon)/edit (`pencil` icon) the due date for the card. If the due date is furhter than two weeks, it will appear grey; if it is in the range of two weeks - yellow; if overdue - red."<br>`docs/For_Users/card.md#Card options`: "Add member/due date to the task by hovering over the task, clicking the Ellipsis icon and selecting Add Members/Add Due Date"<br>`依据通用经验`: 未登录用户无权修改。 |
| 为子任务设置到期日_反向 | for_users | 用户已登录，卡片详情弹窗已打开，且已有子任务存在 用户已登录，已打开卡片详情视图，且该卡片中至少存在一条子任务。 | 1. 在日期选择器中选择过去的某一天并保存。<br>1. 未登录用户尝试直接通过 URL 操作设置子任务到期日。<br>1. 为子任务选择一个过去的日期<br>1. 在日期输入中输入无效格式如 "abc" | 1. 系统允许保存（若未限制），且到期日立即显示为红色（overdue）。<br>1. 系统拒绝操作，提示登录或权限不足。<br>1. 系统可能允许或给出警告（观察实际行为）<br>1. 系统拒绝无效输入，不保存 | `docs/For_Users/card.md#Card options`: "Tasks can be assigned with a member or a due date: to do this click on the `ellipsis` icon and choose appriopriate option (\"Edit Due Date\" or \"Edit Members\"). This informations will be displayed at the right side of the appriopriate task."<br>`docs/For_Users/card.md#Card options`: "Due date: Here you can add (click on `+` icon)/edit (`pencil` icon) the due date for the card. If the due date is furhter than two weeks, it will appear grey; if it is in the range of two weeks - yellow; if overdue - red."<br>`docs/For_Users/card.md#Card options`: "Add member/due date to the task by hovering over the task, clicking the Ellipsis icon and selecting Add Members/Add Due Date"<br>`依据通用经验`: 未登录用户无权修改。 |
