# 删除列表
by: case_designer, case_prospector
功能点编码: fu-list-delete

## 关联功能
- 编码: fu-list-delete
- 模块: For Users
- 依赖前置功能点: fc-board-view, fu-board-create, fu-list-create

## 前置条件
用户已登录，在看板视图中，且存在可删除的列表
用户已登录，当前处于某看板视图，看板中存在至少一个列表，且用户拥有编辑该看板的权限。

## 用例列表

### 删除空列表 [正向]
步骤:
1. 在看板中，点击目标列表右上角的省略号（ellipsis）图标。
2. 在菜单中选择 "Delete List"。
3. 在确认弹窗中点击确认删除。

预期:
1. 确认弹窗关闭，该列表从看板中消失。
2. 列表内无卡片，因此无卡片被删除。

### 删除包含卡片的列表 [边界]
步骤:
1. 选择一个包含卡片的列表，执行删除操作。

预期:
1. 系统弹出确认弹窗，提示列表内含有卡片及卡片数量。
2. 确认后列表及其内部所有卡片一并删除（或按系统策略处理）。

### 取消删除操作 [替代]
步骤:
1. 点击 "Delete List" 后，在确认弹窗中点击 Cancel 或关闭弹窗。

预期:
1. 列表保留，未发生删除。

### 无权限用户尝试删除 [负向]
步骤:
1. 以仅查看权限的用户身份尝试删除列表。

预期:
1. 列表菜单中无 Delete List 选项，或点击后提示权限不足。

### 通过 Edit List 菜单删除列表 [正向]
步骤:
1. 点击列表标题旁的 "Edit List" (ellipsis) 按钮
2. 在弹出的菜单中选择 "Delete List"
3. 如弹出确认对话框，点击确认

预期:
1. 列表菜单弹出
2. 列表从看板中移除

### 删除包含卡片的列表 [边界] （来自 case_prospector）
步骤:
1. 选择一个含有卡片的列表
2. 执行删除操作

预期:
1. 系统可能弹出确认警告提示列表内卡片将被删除
2. 确认后列表及内部卡片一并移除

### 无权限用户删除 [负向]
步骤:
1. 以非管理员/只读权限用户尝试删除列表

预期:
1. 无 Delete List 选项或操作被拒绝

## 来源依据
- `docs/For_Users/list.md#Creating, editing and deleting the list`: "delete list (clicking it will open an additional confirmation pop-up)"
- `依据通用经验`: 含卡片列表删除需二次确认、无权限保护。
- `docs/For_Users/list.md#Creating, editing and deleting the list`: "Click the Edit List button and select Delete List to remove the list"
- `依据通用经验`: 删除含内容的列表通常需要二次确认

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 删除列表_正向 | for_users | 用户已登录，在看板视图中，且存在可删除的列表 用户已登录，当前处于某看板视图，看板中存在至少一个列表，且用户拥有编辑该看板的权限。 | 1. 在看板中，点击目标列表右上角的省略号（ellipsis）图标。<br>2. 在菜单中选择 "Delete List"。<br>3. 在确认弹窗中点击确认删除。<br>1. 点击 "Delete List" 后，在确认弹窗中点击 Cancel 或关闭弹窗。<br>1. 点击列表标题旁的 "Edit List" (ellipsis) 按钮<br>2. 在弹出的菜单中选择 "Delete List"<br>3. 如弹出确认对话框，点击确认 | 1. 确认弹窗关闭，该列表从看板中消失。<br>2. 列表内无卡片，因此无卡片被删除。<br>1. 列表保留，未发生删除。<br>1. 列表菜单弹出<br>2. 列表从看板中移除 | `docs/For_Users/list.md#Creating, editing and deleting the list`: "delete list (clicking it will open an additional confirmation pop-up)"<br>`docs/For_Users/list.md#Creating, editing and deleting the list`: "Click the Edit List button and select Delete List to remove the list"<br>`依据通用经验`: 含卡片列表删除需二次确认、无权限保护。<br>`依据通用经验`: 删除含内容的列表通常需要二次确认 |
| 删除列表_反向 | for_users | 用户已登录，在看板视图中，且存在可删除的列表 用户已登录，当前处于某看板视图，看板中存在至少一个列表，且用户拥有编辑该看板的权限。 | 1. 选择一个包含卡片的列表，执行删除操作。<br>1. 以仅查看权限的用户身份尝试删除列表。<br>1. 选择一个含有卡片的列表<br>2. 执行删除操作<br>1. 以非管理员/只读权限用户尝试删除列表 | 1. 系统弹出确认弹窗，提示列表内含有卡片及卡片数量。<br>2. 确认后列表及其内部所有卡片一并删除（或按系统策略处理）。<br>1. 列表菜单中无 Delete List 选项，或点击后提示权限不足。<br>1. 系统可能弹出确认警告提示列表内卡片将被删除<br>2. 确认后列表及内部卡片一并移除<br>1. 无 Delete List 选项或操作被拒绝 | `docs/For_Users/list.md#Creating, editing and deleting the list`: "delete list (clicking it will open an additional confirmation pop-up)"<br>`docs/For_Users/list.md#Creating, editing and deleting the list`: "Click the Edit List button and select Delete List to remove the list"<br>`依据通用经验`: 含卡片列表删除需二次确认、无权限保护。<br>`依据通用经验`: 删除含内容的列表通常需要二次确认 |
