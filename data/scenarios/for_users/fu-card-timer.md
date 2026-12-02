# 启动/暂停/编辑卡片计时器
by: case_designer, case_prospector
功能点编码: fu-card-timer

## 关联功能
- 编码: fu-card-timer
- 模块: For Users
- 依赖前置功能点: fc-board-view, fu-list-create, fc-card-open-detail

## 前置条件
用户已登录，卡片详情弹窗已打开
用户已登录，已打开目标卡片的详情视图（Card View）。

## 用例列表

### 启动计时器 [正向]
步骤:
1. 在卡片详情右侧的 Timer 区域，点击时钟图标或计时器显示区域。

预期:
1. 计时器开始计时，显示区域变为绿色（running 状态）。
2. 计时器数值实时递增。

### 暂停计时器 [正向]
步骤:
1. 在计时器处于运行状态时，再次点击时钟图标或计时器显示区域。

预期:
1. 计时器停止计时，绿色状态消失（恢复常规显示）。
2. 计时器数值停留在当前计时时长。

### 手动编辑计时器时间 [替代]
步骤:
1. 在 Timer 区域点击铅笔（Edit Timer）按钮。
2. 在弹出的编辑框中输入新的时间值。
3. 确认保存。

预期:
1. 计时器显示更新为手动输入的时间值。

### 重置计时器 [替代]
步骤:
1. 在 Edit Timer 弹窗中选择重置选项（若有）。

预期:
1. 计时器时间清零或恢复默认值。

### 编辑为非数字或异常时间值 [边界]
步骤:
1. 在 Edit Timer 中输入字母、负数或超过合理范围的时间值。

预期:
1. 系统拒绝无效输入，显示校验提示或自动重置为上次有效值。

### 未登录用户操作计时器 [负向]
步骤:
1. 未登录用户尝试直接访问卡片详情并启动计时器。

预期:
1. 系统重定向到登录页面或提示无权限。

### 启动计时器 [正向] （来自 case_prospector）
步骤:
1. 在卡片详情右侧的 Timer 区域，点击时钟图标或 "Start Timer"
2. 观察计时器状态

预期:
1. 计时器开始计时，时间数字开始增加
2. 按钮文字变为 "Stop Timer" 或暂停图标

### 暂停计时器 [正向] （来自 case_prospector）
步骤:
1. 在计时器运行时，点击 "Stop Timer" 或暂停图标

预期:
1. 计时器停止，显示已计时间
2. 按钮恢复为 "Start Timer"

### 通过 Edit Timer 手动设置时间 [替代]
步骤:
1. 点击 Timer 区域的 "Edit Timer" 按钮
2. 在弹出的输入框中手动输入时间（如 01:30:00）
3. 确认保存

预期:
1. 时间编辑弹窗/输入框出现
2. 输入的时间被接受
3. 计时器显示手动设置的时间

### 设置超过24小时的时间 [边界]
步骤:
1. 在 Edit Timer 中输入超过 24 小时的时间

预期:
1. 系统允许或给出限制提示（观察实际行为）

### 无效时间格式 [负向]
步骤:
1. 在 Edit Timer 中输入 "abc" 或 "25:00:00"

预期:
1. 系统拒绝无效格式，不保存

## 来源依据
- `docs/For_Users/card.md#Card options`: Timer: Using timer you can track the time it takes you to complete the task. Click on the timer to start/pause it, and click `pencil` button to edit the time manually or reset timer. When the timer runs it appears green.
- `依据通用经验`: 非法时间格式、未登录访问。
- `docs/For_Users/card.md#Card options`: "Click the Timer icon to start/stop the timer, or Edit Timer to manually set the time"
- `依据实测观察`: Timer 区域显示 "00:00" 和 "Edit Timer" 按钮，以及时钟图标

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 启动/暂停/编辑卡片计时器_正向 | for_users | 用户已登录，卡片详情弹窗已打开 用户已登录，已打开目标卡片的详情视图（Card View）。 | 1. 在卡片详情右侧的 Timer 区域，点击时钟图标或计时器显示区域。<br>1. 在计时器处于运行状态时，再次点击时钟图标或计时器显示区域。<br>1. 在 Timer 区域点击铅笔（Edit Timer）按钮。<br>2. 在弹出的编辑框中输入新的时间值。<br>3. 确认保存。<br>1. 在 Edit Timer 弹窗中选择重置选项（若有）。<br>1. 在卡片详情右侧的 Timer 区域，点击时钟图标或 "Start Timer"<br>2. 观察计时器状态<br>1. 在计时器运行时，点击 "Stop Timer" 或暂停图标<br>1. 点击 Timer 区域的 "Edit Timer" 按钮<br>2. 在弹出的输入框中手动输入时间（如 01:30:00）<br>3. 确认保存 | 1. 计时器开始计时，显示区域变为绿色（running 状态）。<br>2. 计时器数值实时递增。<br>1. 计时器停止计时，绿色状态消失（恢复常规显示）。<br>2. 计时器数值停留在当前计时时长。<br>1. 计时器显示更新为手动输入的时间值。<br>1. 计时器时间清零或恢复默认值。<br>1. 计时器开始计时，时间数字开始增加<br>2. 按钮文字变为 "Stop Timer" 或暂停图标<br>1. 计时器停止，显示已计时间<br>2. 按钮恢复为 "Start Timer"<br>1. 时间编辑弹窗/输入框出现<br>2. 输入的时间被接受<br>3. 计时器显示手动设置的时间 | `docs/For_Users/card.md#Card options`: Timer: Using timer you can track the time it takes you to complete the task. Click on the timer to start/pause it, and click `pencil` button to edit the time manually or reset timer. When the timer runs it appears green.<br>`docs/For_Users/card.md#Card options`: "Click the Timer icon to start/stop the timer, or Edit Timer to manually set the time"<br>`依据通用经验`: 非法时间格式、未登录访问。 |
| 启动/暂停/编辑卡片计时器_反向 | for_users | 用户已登录，卡片详情弹窗已打开 用户已登录，已打开目标卡片的详情视图（Card View）。 | 1. 在 Edit Timer 中输入字母、负数或超过合理范围的时间值。<br>1. 未登录用户尝试直接访问卡片详情并启动计时器。<br>1. 在 Edit Timer 中输入超过 24 小时的时间<br>1. 在 Edit Timer 中输入 "abc" 或 "25:00:00" | 1. 系统拒绝无效输入，显示校验提示或自动重置为上次有效值。<br>1. 系统重定向到登录页面或提示无权限。<br>1. 系统允许或给出限制提示（观察实际行为）<br>1. 系统拒绝无效格式，不保存 | `docs/For_Users/card.md#Card options`: Timer: Using timer you can track the time it takes you to complete the task. Click on the timer to start/pause it, and click `pencil` button to edit the time manually or reset timer. When the timer runs it appears green.<br>`docs/For_Users/card.md#Card options`: "Click the Timer icon to start/stop the timer, or Edit Timer to manually set the time"<br>`依据通用经验`: 非法时间格式、未登录访问。 |
