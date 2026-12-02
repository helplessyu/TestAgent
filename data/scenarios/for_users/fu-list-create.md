# 在看板中创建列表
by: case_designer, case_prospector
功能点编码: fu-list-create

## 关联功能
- 编码: fu-list-create
- 模块: For Users
- 依赖前置功能点: fc-board-view, fu-board-create

## 前置条件
用户已登录，且在看板视图中
用户已登录，当前处于某看板视图，且用户拥有编辑该看板的权限。

## 用例列表

### 在看板右侧创建新列表 [正向]
步骤:
1. 在看板视图中，点击最右侧的 "+ add list" 按钮。
2. 输入列表名称（例如："In Progress"）。
3. 点击绿色的 "Add List" 按钮确认。

预期:
1. 新列表出现在看板最右侧。
2. 系统自动弹出一个新的 "+ add list" 输入框，方便连续创建。

### 连续创建多个列表 [替代]
步骤:
1. 创建第一个列表并确认。
2. 不点击 Cancel，直接在新弹出的输入框中输入第二个列表名称并确认。

预期:
1. 第二个列表紧跟第一个列表右侧生成。
2. 系统继续弹出新的创建输入框。

### 取消列表创建 [边界]
步骤:
1. 点击 "+ add list" 后输入名称。
2. 点击 "Cancel" 或点击看板其他区域。

预期:
1. 列表未创建，输入框关闭。若已输入名称，仅点击 Cancel 可取消；点击空白处不会取消（根据文档）。

### 创建空名称列表 [边界]
步骤:
1. 点击 "+ add list" 后不输入任何内容。
2. 直接点击 "Add List"。

预期:
1. 系统拒绝创建空名称列表，显示必填提示或按钮置灰。

### 无编辑权限时创建列表 [负向]
步骤:
1. 以仅查看权限的用户身份尝试点击 "+ add list"。

预期:
1. 创建按钮不可见，或点击后提示权限不足。

### 点击 Add List 创建新列表 [正向]
步骤:
1. 在看板视图最右侧（或列表间隙）找到 "Add List" 按钮
2. 点击按钮
3. 在弹出的输入框中输入列表名称
4. 点击 "Add List" 确认

预期:
1. 出现列表名称输入框和 Add List/Cancel 按钮
2. 名称显示在输入框
3. 新列表出现在看板中

### 创建空名称列表 [负向]
步骤:
1. 点击 Add List 按钮
2. 不输入名称直接点击 Add List

预期:
1. 系统拒绝创建空名称列表或给出提示

### 创建重复名称列表 [负向]
步骤:
1. 输入一个已存在的列表名称
2. 点击 Add List

预期:
1. 系统允许（看板中可存在同名列表）或给出提示（观察实际行为）

## 来源依据
- `docs/For_Users/list.md#Creating, editing and deleting the list`: "To create a list, click on the '+add list' button on the board, write a name and confirm it by clicking on the green 'Add List' button. It will automatically open a new pop-up window to create a next list. If you don't want to do it, simply click 'Cancel' or start doing anything else and it will automatically close."
- `依据通用经验`: 空名称、无权限。
- `docs/For_Users/list.md#Creating, editing and deleting the list`: "Click the Add List button to create a new list on the board"
- `依据实测观察`: 点击 Add List 后出现 "Enter list name..." 输入框，含 Cancel 和 Add List 按钮

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 在看板中创建列表_正向 | for_users | 用户已登录，且在看板视图中 用户已登录，当前处于某看板视图，且用户拥有编辑该看板的权限。 | 1. 在看板视图中，点击最右侧的 "+ add list" 按钮。<br>2. 输入列表名称（例如："In Progress"）。<br>3. 点击绿色的 "Add List" 按钮确认。<br>1. 创建第一个列表并确认。<br>2. 不点击 Cancel，直接在新弹出的输入框中输入第二个列表名称并确认。<br>1. 在看板视图最右侧（或列表间隙）找到 "Add List" 按钮<br>2. 点击按钮<br>3. 在弹出的输入框中输入列表名称<br>4. 点击 "Add List" 确认 | 1. 新列表出现在看板最右侧。<br>2. 系统自动弹出一个新的 "+ add list" 输入框，方便连续创建。<br>1. 第二个列表紧跟第一个列表右侧生成。<br>2. 系统继续弹出新的创建输入框。<br>1. 出现列表名称输入框和 Add List/Cancel 按钮<br>2. 名称显示在输入框<br>3. 新列表出现在看板中 | `docs/For_Users/list.md#Creating, editing and deleting the list`: "To create a list, click on the '+add list' button on the board, write a name and confirm it by clicking on the green 'Add List' button. It will automatically open a new pop-up window to create a next list. If you don't want to do it, simply click 'Cancel' or start doing anything else and it will automatically close."<br>`docs/For_Users/list.md#Creating, editing and deleting the list`: "Click the Add List button to create a new list on the board"<br>`依据通用经验`: 空名称、无权限。 |
| 在看板中创建列表_反向 | for_users | 用户已登录，且在看板视图中 用户已登录，当前处于某看板视图，且用户拥有编辑该看板的权限。 | 1. 点击 "+ add list" 后输入名称。<br>2. 点击 "Cancel" 或点击看板其他区域。<br>1. 点击 "+ add list" 后不输入任何内容。<br>2. 直接点击 "Add List"。<br>1. 以仅查看权限的用户身份尝试点击 "+ add list"。<br>1. 点击 Add List 按钮<br>2. 不输入名称直接点击 Add List<br>1. 输入一个已存在的列表名称<br>2. 点击 Add List | 1. 列表未创建，输入框关闭。若已输入名称，仅点击 Cancel 可取消；点击空白处不会取消（根据文档）。<br>1. 系统拒绝创建空名称列表，显示必填提示或按钮置灰。<br>1. 创建按钮不可见，或点击后提示权限不足。<br>1. 系统拒绝创建空名称列表或给出提示<br>1. 系统允许（看板中可存在同名列表）或给出提示（观察实际行为） | `docs/For_Users/list.md#Creating, editing and deleting the list`: "To create a list, click on the '+add list' button on the board, write a name and confirm it by clicking on the green 'Add List' button. It will automatically open a new pop-up window to create a next list. If you don't want to do it, simply click 'Cancel' or start doing anything else and it will automatically close."<br>`docs/For_Users/list.md#Creating, editing and deleting the list`: "Click the Add List button to create a new list on the board"<br>`依据通用经验`: 空名称、无权限。 |
