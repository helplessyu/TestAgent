# 按到期日过滤卡片
by: case_designer, case_prospector
功能点编码: fc-board-filter-due-date

## 关联功能
- 编码: fc-board-filter-due-date
- 模块: board
- 依赖前置功能点: fc-board-view

## 前置条件
用户已登录并进入看板主界面，看板中存在带有到期日的卡片。
用户已进入看板主界面；看板中存在已设置到期日的卡片。

## 用例列表

### 按今天到期过滤 [正向]
步骤:
1. 点击顶部工具栏 "Filter by Due Date"
2. 选择 "Today" 选项
3. 确认过滤生效

预期:
1. 仅显示到期日为今天的卡片
2. 过滤结果数量正确显示在工具栏

### 按本周到期过滤 [正向]
步骤:
1. 点击 "Filter by Due Date"
2. 选择 "This Week" 选项
3. 确认过滤生效

预期:
1. 显示到期日落在本周内的卡片
2. 过滤结果数量正确更新

### 清除到期日过滤 [替代]
步骤:
1. 在已启用到期日过滤的状态下，点击清除 / Remove Filter
2. 观察卡片显示

预期:
1. 看板恢复显示所有卡片
2. 过滤结果数量恢复为全部卡片数

### 跨时区边界情况 [边界]
步骤:
1. 用户所在时区与看板默认时区不同
2. 选择 "Today" 过滤

预期:
1. 到期日按统一规则计算（以服务器/用户本地午夜为界）
2. 结果与预期时区一致，无重复或遗漏

### 按有匹配的过去到期日筛选 [正向]
步骤:
1. 点击 "Filter by Due Date"
2. 选择一个在此之前有卡片到期的过去日期
3. 点击 "Save" 按钮

预期:
1. 看板显示已过期的卡片

### 按早于最早到期日的日期筛选 [负向]
步骤:
1. 点击 "Filter by Due Date"
2. 选择最早卡片之前的过去日期或范围
3. 点击 "Save" 按钮

预期:
1. 看板显示为空状态
2. 过滤结果数量为 0

### 通过日期选择器按到期日过滤 [正向]
步骤:
1. 在看板主界面点击 "Filter by Due Date" 按钮
2. 在弹出的日期选择器中选择目标日期
3. 点击 "Save" 按钮

预期:
1. 弹出 "Filter by Due Date" 对话框，显示日历选择器
2. 选中的日期高亮显示
3. 看板中只显示到期日匹配所选日期的卡片

### 在过滤后取消过滤 [替代]
步骤:
1. 已设置到期日过滤条件
2. 再次点击 "Filter by Due Date" 按钮
3. 点击 "Remove" 按钮

预期:
1. 弹出过滤对话框显示当前过滤条件
2. 过滤条件被清除
3. 看板恢复显示所有卡片

### 勾选 "Show Cards Just For Selected Day" [边界]
步骤:
1. 点击 "Filter by Due Date" 按钮
2. 选择目标日期
3. 勾选 "Show Cards Just For Selected Day" 复选框
4. 点击 "Save" 按钮

预期:
1. 弹出过滤对话框
2. 复选框变为选中状态
3. 看板中只显示所选日期当天的卡片

### 勾选 "Include Task Due Dates" [边界]
步骤:
1. 点击 "Filter by Due Date" 按钮
2. 选择目标日期
3. 勾选 "Include Task Due Dates" 复选框
4. 点击 "Save" 按钮

预期:
1. 弹出过滤对话框
2. 复选框变为选中状态
3. 看板中显示到期日匹配所选日期的卡片，同时包含任务到期日匹配的卡片

### 输入无效日期格式 [负向]
步骤:
1. 点击 "Filter by Due Date" 按钮
2. 在 "Enter due date..." 输入框中输入无效日期格式（如 "abc"）

预期:
1. 弹出过滤对话框
2. 输入框接受文本输入但可能不执行过滤或提示格式错误

## 来源依据
- `docs/For_Users/board.md#Board additional options`: Filter cards by labels (also create/edit the labels).
- `依据通用经验`: 到期日过滤的时区边界与无匹配异常
- `依据实测观察`: 实测观察到点击 "Filter by Due Date" 按钮后弹出对话框，包含日期选择器、"Show Cards Just For Selected Day" 和 "Include Task Due Dates" 复选框、"Remove" 和 "Save" 按钮。

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 按到期日过滤卡片_正向 | board | 用户已登录并进入看板主界面，看板中存在带有到期日的卡片。 用户已进入看板主界面；看板中存在已设置到期日的卡片。 | 1. 点击顶部工具栏 "Filter by Due Date"<br>2. 选择 "Today" 选项<br>3. 确认过滤生效<br>1. 点击 "Filter by Due Date"<br>2. 选择 "This Week" 选项<br>3. 确认过滤生效<br>1. 在已启用到期日过滤的状态下，点击清除 / Remove Filter<br>2. 观察卡片显示<br>1. 在看板主界面点击 "Filter by Due Date" 按钮<br>2. 在弹出的日期选择器中选择目标日期<br>3. 点击 "Save" 按钮<br>1. 已设置到期日过滤条件<br>2. 再次点击 "Filter by Due Date" 按钮<br>3. 点击 "Remove" 按钮 | 1. 仅显示到期日为今天的卡片<br>2. 过滤结果数量正确显示在工具栏<br>1. 显示到期日落在本周内的卡片<br>2. 过滤结果数量正确更新<br>1. 看板恢复显示所有卡片<br>2. 过滤结果数量恢复为全部卡片数<br>1. 弹出 "Filter by Due Date" 对话框，显示日历选择器<br>2. 选中的日期高亮显示<br>3. 看板中只显示到期日匹配所选日期的卡片<br>1. 弹出过滤对话框显示当前过滤条件<br>2. 过滤条件被清除<br>3. 看板恢复显示所有卡片 | `docs/For_Users/board.md#Board additional options`: Filter cards by labels (also create/edit the labels).<br>`依据通用经验`: 到期日过滤的时区边界与无匹配异常 |
| 按到期日过滤卡片_反向 | board | 用户已登录并进入看板主界面，看板中存在带有到期日的卡片。 用户已进入看板主界面；看板中存在已设置到期日的卡片。 | 1. 用户所在时区与看板默认时区不同<br>2. 选择 "Today" 过滤<br>1. 点击 "Filter by Due Date"<br>2. 选择无法匹配的过去日期或范围（若界面允许自定义）<br>1. 点击 "Filter by Due Date" 按钮<br>2. 选择目标日期<br>3. 勾选 "Show Cards Just For Selected Day" 复选框<br>4. 点击 "Save" 按钮<br>1. 点击 "Filter by Due Date" 按钮<br>2. 选择目标日期<br>3. 勾选 "Include Task Due Dates" 复选框<br>4. 点击 "Save" 按钮<br>1. 点击 "Filter by Due Date" 按钮<br>2. 在 "Enter due date..." 输入框中输入无效日期格式（如 "abc"） | 1. 到期日按统一规则计算（以服务器/用户本地午夜为界）<br>2. 结果与预期时区一致，无重复或遗漏<br>1. 看板显示为空状态<br>2. 过滤结果数量为 0<br>1. 弹出过滤对话框<br>2. 复选框变为选中状态<br>3. 看板中只显示所选日期当天的卡片<br>1. 弹出过滤对话框<br>2. 复选框变为选中状态<br>3. 看板中显示到期日匹配所选日期的卡片，同时包含任务到期日匹配的卡片<br>1. 弹出过滤对话框<br>2. 输入框接受文本输入但可能不执行过滤或提示格式错误 | `docs/For_Users/board.md#Board additional options`: Filter cards by labels (also create/edit the labels).<br>`依据通用经验`: 到期日过滤的时区边界与无匹配异常 |
