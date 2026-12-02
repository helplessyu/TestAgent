# 按标签过滤卡片
by: case_designer, case_prospector
功能点编码: fc-board-filter-labels

## 关联功能
- 编码: fc-board-filter-labels
- 模块: board
- 依赖前置功能点: fc-board-view

## 前置条件
用户已登录并进入看板主界面，看板中存在带有标签的卡片。
用户已进入看板主界面；看板中存在多张卡片，且部分卡片已打标签。

## 用例列表

### 按单个标签过滤卡片 [正向]
步骤:
1. 点击顶部工具栏 "Filter By Labels"
2. 在下拉面板中勾选标签 "Bug"
3. 确认过滤生效

预期:
1. 仅显示包含 "Bug" 标签的卡片
2. 过滤后面板显示过滤结果数量
3. 不含该标签的卡片被隐藏

### 按多个标签过滤卡片 [正向]
步骤:
1. 点击 "Filter By Labels"
2. 同时勾选标签 "Bug" 与 "High Priority"
3. 确认过滤生效

预期:
1. 显示包含任一标签的卡片（在 Any Match 模式下）
2. 若关闭 Any Match，仅显示同时包含两个标签的卡片
3. 过滤结果数量正确更新

### 清除标签过滤 [替代]
步骤:
1. 在已启用标签过滤的状态下，点击清除 / Remove Filter
2. 观察卡片显示

预期:
1. 看板恢复显示所有卡片
2. 过滤结果数量恢复为全部卡片数

### 过滤无标签的卡片 [边界]
步骤:
1. 选择一个标签进行过滤
2. 观察未打任何标签的卡片

预期:
1. 未打标签的卡片在全匹配及单标签过滤下被隐藏

### 过滤不存在的标签 [负向]
步骤:
1. 在标签过滤搜索框中输入不存在的标签名称
2. 尝试确认过滤

预期:
1. 下拉列表显示空或"无匹配标签"
2. 确认后看板显示为空或保持原状

### 选择单个标签过滤 [正向]
步骤:
1. 在看板主界面点击 "Filter By Labels" 按钮
2. 在弹出的标签列表中点击一个标签（如 "Sample Label"）

预期:
1. 弹出 "Filter By Labels" 对话框，显示所有可用标签
2. 所选标签变为选中状态
3. 看板中只显示包含所选标签的卡片

### 选择多个标签组合过滤 [边界]
步骤:
1. 点击 "Filter By Labels" 按钮
2. 在弹出的标签列表中点击多个标签

预期:
1. 弹出标签选择对话框
2. 多个标签变为选中状态
3. 看板中显示包含任一（或全部，取决于 Any Match 模式）所选标签的卡片

### 搜索不存在的标签 [负向]
步骤:
1. 点击 "Filter By Labels" 按钮
2. 在 "Search labels or create one..." 输入框中输入一个不存在的标签名

预期:
1. 弹出标签选择对话框
2. 标签列表中不显示匹配项
3. 显示 "Create new label" 按钮或提示无匹配标签

### 清空标签过滤 [边界]
步骤:
1. 已设置标签过滤条件
2. 再次点击 "Filter By Labels" 按钮
3. 取消所有已选中的标签

预期:
1. 弹出标签选择对话框显示当前已选标签
2. 所有标签变为未选中状态
3. 看板恢复显示所有卡片

## 来源依据
- `docs/For_Users/board.md#Board additional options`: Filter cards by labels (also create/edit the labels).
- `依据通用经验`: 过滤边界与无效输入异常
- `依据实测观察`: 实测观察到点击 "Filter By Labels" 按钮后弹出对话框，包含搜索输入框、"Create new label" 按钮和标签列表（Best Practices、Docs、Sample Label、Unique Feature），每个标签旁有 "Edit Label" 按钮。

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 按标签过滤卡片_正向 | board | 用户已登录并进入看板主界面，看板中存在带有标签的卡片。 用户已进入看板主界面；看板中存在多张卡片，且部分卡片已打标签。 | 1. 点击顶部工具栏 "Filter By Labels"<br>2. 在下拉面板中勾选标签 "Bug"<br>3. 确认过滤生效<br>1. 点击 "Filter By Labels"<br>2. 同时勾选标签 "Bug" 与 "High Priority"<br>3. 确认过滤生效<br>1. 在已启用标签过滤的状态下，点击清除 / Remove Filter<br>2. 观察卡片显示<br>1. 在看板主界面点击 "Filter By Labels" 按钮<br>2. 在弹出的标签列表中点击一个标签（如 "Sample Label"） | 1. 仅显示包含 "Bug" 标签的卡片<br>2. 过滤后面板显示过滤结果数量<br>3. 不含该标签的卡片被隐藏<br>1. 显示包含任一标签的卡片（在 Any Match 模式下）<br>2. 若关闭 Any Match，仅显示同时包含两个标签的卡片<br>3. 过滤结果数量正确更新<br>1. 看板恢复显示所有卡片<br>2. 过滤结果数量恢复为全部卡片数<br>1. 弹出 "Filter By Labels" 对话框，显示所有可用标签<br>2. 所选标签变为选中状态<br>3. 看板中只显示包含所选标签的卡片 | `docs/For_Users/board.md#Board additional options`: Filter cards by labels (also create/edit the labels).<br>`依据通用经验`: 过滤边界与无效输入异常 |
| 按标签过滤卡片_反向 | board | 用户已登录并进入看板主界面，看板中存在带有标签的卡片。 用户已进入看板主界面；看板中存在多张卡片，且部分卡片已打标签。 | 1. 选择一个标签进行过滤<br>2. 观察未打任何标签的卡片<br>1. 在标签过滤搜索框中输入不存在的标签名称<br>2. 尝试确认过滤<br>1. 点击 "Filter By Labels" 按钮<br>2. 在弹出的标签列表中点击多个标签<br>1. 点击 "Filter By Labels" 按钮<br>2. 在 "Search labels or create one..." 输入框中输入一个不存在的标签名<br>1. 已设置标签过滤条件<br>2. 再次点击 "Filter By Labels" 按钮<br>3. 取消所有已选中的标签 | 1. 未打标签的卡片在全匹配及单标签过滤下被隐藏<br>1. 下拉列表显示空或"无匹配标签"<br>2. 确认后看板显示为空或保持原状<br>1. 弹出标签选择对话框<br>2. 多个标签变为选中状态<br>3. 看板中显示包含任一（或全部，取决于 Any Match 模式）所选标签的卡片<br>1. 弹出标签选择对话框<br>2. 标签列表中不显示匹配项<br>3. 显示 "Create new label" 按钮或提示无匹配标签<br>1. 弹出标签选择对话框显示当前已选标签<br>2. 所有标签变为未选中状态<br>3. 看板恢复显示所有卡片 | `docs/For_Users/board.md#Board additional options`: Filter cards by labels (also create/edit the labels).<br>`依据通用经验`: 过滤边界与无效输入异常 |
