# 切换子任务在看板上的可见性
by: case_designer, case_prospector
功能点编码: fu-card-task-toggle-visibility

## 关联功能
- 编码: fu-card-task-toggle-visibility
- 模块: For Users
- 依赖前置功能点: fc-board-view, fu-list-create, fc-card-open-detail

## 前置条件
用户已登录，卡片详情弹窗已打开
用户已登录，已打开看板视图，且某列表中存在至少一张包含子任务的卡片。

## 用例列表

### 隐藏卡片上的子任务 [正向]
步骤:
1. 在看板视图中，找到带有子任务进度条的卡片。
2. 点击卡片任务栏旁的三角形图标（Toggle Tasks）。

预期:
1. 该卡片下方的子任务列表被折叠隐藏。
2. 三角形图标方向发生变化（例如由向下变为向右）。

结论: 通过
证据: step0_board_initial.png

### 展开卡片上的子任务 [正向]
步骤:
1. 对已隐藏子任务的卡片，再次点击三角形图标。

预期:
1. 该卡片下方的子任务列表重新展开显示。
2. 三角形图标方向恢复。

结论: 通过
证据: step0_board_before.png

### 切换后卡片拖拽行为 [边界]
步骤:
1. 隐藏某卡片的子任务后，将该卡片拖拽到另一列表。

预期:
1. 卡片成功移动到目标列表，子任务仍保持隐藏状态。

结论: 通过
证据: 无截图

### 无子任务的卡片上操作 [负向]
步骤:
1. 找到一张不含子任务的卡片。

预期:
1. 该卡片上不显示任务栏和三角形图标，无法执行切换操作。

结论: 通过
证据: 无截图

### 展开子任务列表 [正向]
步骤:
1. 在卡片详情的 Tasks 区域，如果子任务列表处于折叠状态，点击 "Toggle Tasks" 按钮
2. 观察子任务列表显示状态

预期:
1. 按钮图标状态变化（如三角形方向改变）
2. 子任务列表展开，显示所有子任务

结论: 通过
证据: case_detail_before.png

### 折叠子任务列表 [正向]
步骤:
1. 在子任务列表展开状态下，点击 "Toggle Tasks" 按钮

预期:
1. 按钮图标状态变化
2. 子任务列表折叠，隐藏详细列表

结论: 通过
证据: case_detail_after.png

### 无子任务时点击 Toggle Tasks [边界]
步骤:
1. 在 Tasks 区域无任何子任务时点击 Toggle Tasks

预期:
1. 按钮可能不可用或无可见变化

结论: 通过
证据: 无截图

## 来源依据
- `docs/For_Users/card.md#Card options`: You can toogle tasks visibility on the board: to do this, click on the `triangle` icon near the cards taskbar visible on the list.
- `依据通用经验`: 无子任务时无切换入口。
- `docs/For_Users/card.md#Card options`: "Expand/collapse tasks on the card by clicking the Triangle icon on the card, near the number of tasks"
- `依据实测观察`: Toggle Tasks 按钮位于 Tasks 标题旁，点击后展开/折叠子任务列表

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 切换子任务在看板上的可见性_正向 | for_users | 用户已登录，卡片详情弹窗已打开 用户已登录，已打开看板视图，且某列表中存在至少一张包含子任务的卡片。 | 1. 在看板视图中，找到带有子任务进度条的卡片。<br>2. 点击卡片任务栏旁的三角形图标（Toggle Tasks）。<br>1. 对已隐藏子任务的卡片，再次点击三角形图标。<br>1. 在卡片详情的 Tasks 区域，如果子任务列表处于折叠状态，点击 "Toggle Tasks" 按钮<br>2. 观察子任务列表显示状态<br>1. 在子任务列表展开状态下，点击 "Toggle Tasks" 按钮 | 1. 该卡片下方的子任务列表被折叠隐藏。<br>2. 三角形图标方向发生变化（例如由向下变为向右）。<br>1. 该卡片下方的子任务列表重新展开显示。<br>2. 三角形图标方向恢复。<br>1. 按钮图标状态变化（如三角形方向改变）<br>2. 子任务列表展开，显示所有子任务<br>1. 按钮图标状态变化<br>2. 子任务列表折叠，隐藏详细列表 | `docs/For_Users/card.md#Card options`: You can toogle tasks visibility on the board: to do this, click on the `triangle` icon near the cards taskbar visible on the list.<br>`docs/For_Users/card.md#Card options`: "Expand/collapse tasks on the card by clicking the Triangle icon on the card, near the number of tasks"<br>`依据通用经验`: 无子任务时无切换入口。 |
| 切换子任务在看板上的可见性_反向 | for_users | 用户已登录，卡片详情弹窗已打开 用户已登录，已打开看板视图，且某列表中存在至少一张包含子任务的卡片。 | 1. 隐藏某卡片的子任务后，将该卡片拖拽到另一列表。<br>1. 找到一张不含子任务的卡片。<br>1. 在 Tasks 区域无任何子任务时点击 Toggle Tasks | 1. 卡片成功移动到目标列表，子任务仍保持隐藏状态。<br>1. 该卡片上不显示任务栏和三角形图标，无法执行切换操作。<br>1. 按钮可能不可用或无可见变化 | `docs/For_Users/card.md#Card options`: You can toogle tasks visibility on the board: to do this, click on the `triangle` icon near the cards taskbar visible on the list.<br>`docs/For_Users/card.md#Card options`: "Expand/collapse tasks on the card by clicking the Triangle icon on the card, near the number of tasks"<br>`依据通用经验`: 无子任务时无切换入口。 |
