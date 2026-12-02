# 删除看板
by: case_designer, case_prospector
功能点编码: fu-board-delete

## 关联功能
- 编码: fu-board-delete
- 模块: For Users
- 依赖前置功能点: fc-board-view

## 前置条件
用户已登录且已进入某看板视图；当前用户具有 Project manager 权限。
用户已登录且当前位于看板页面，用户具有管理员权限

## 用例列表

### 通过侧栏菜单删除看板 [正向]
步骤:
1. 在侧栏悬停目标看板名称，点击出现的省略号菜单。
2. 选择 "Delete Board" 选项。
3. 在确认弹窗中点击确认删除。

预期:
1. 侧栏显示看板管理菜单，包含 Delete Board 选项。
2. 弹出二次确认对话框，提示删除后果（如所有卡片和列表将被删除）。
3. 看板被删除，自动切换到该项目下的其他看板（若存在），侧栏中该看板消失。

### 通过 Board additional options 删除看板 [替代]
步骤:
1. 在看板视图中点击 "Edit Board" 入口（如顶部设置栏或侧栏）。
2. 选择 "Delete Board"。
3. 确认删除。

预期:
1. Edit Board 菜单中包含 Delete Board 选项。
2. 二次确认弹窗出现。
3. 看板删除成功，侧栏同步更新。

### 删除确认弹窗取消 [边界]
步骤:
1. 侧栏点击看板省略号菜单，选择 Delete Board。
2. 在确认弹窗中点击 Cancel/关闭弹窗。

预期:
1. 确认弹窗关闭。
2. 看板未被删除，所有数据保持原样，视图和侧栏无变化。

### 非 Project manager 尝试删除看板 [负向]
步骤:
1. 以 Editor/Commenter/Viewer 角色登录。
2. 悬停侧栏看板名称查看菜单。

预期:
1. 省略号菜单不可见或菜单中不包含 Delete Board 选项。
2. 无法删除看板。

### 通过菜单删除 [正向]
步骤:
1. 在看板页面点击标题旁的 "..." 或菜单按钮
2. 选择 "Delete" 或删除选项
3. 在确认对话框中确认删除

预期:
1. 菜单展开并显示删除选项
2. 弹出确认删除对话框，提示删除后果
3. 看板被删除，页面跳转或提示删除成功

### 取消删除操作 [替代]
步骤:
1. 打开删除确认对话框
2. 点击 "Cancel" 或关闭对话框

预期:
1. 对话框关闭
2. 看板未被删除，数据保持原样

### 删除后尝试访问 [边界]
步骤:
1. 删除看板
2. 尝试通过浏览器后退或历史记录访问该看板

预期:
1. 页面提示看板不存在或无权访问
2. 无法查看已删除看板内容

### 非管理员尝试删除 [负向]
步骤:
1. 以普通成员身份登录
2. 尝试删除看板

预期:
1. 菜单中不显示删除选项，或删除按钮置灰
2. 尝试操作时提示权限不足

## 来源依据
- `docs/For_Users/board.md#Board additional options`: "If you want to edit or delete your board, open the ellipsis menu in the sidebar"
- `docs/For_Users/board.md#Board permissions`: "Project manager: manage boards and add members"
- `docs/For_Users/board.md#Board additional options`: Board additional options - Delete Board
- `依据实测观察`: 看板菜单中包含删除选项，删除前有确认对话框

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 删除看板_正向 | for_users | 用户已登录且已进入某看板视图；当前用户具有 Project manager 权限。 用户已登录且当前位于看板页面，用户具有管理员权限 | 1. 在侧栏悬停目标看板名称，点击出现的省略号菜单。<br>2. 选择 "Delete Board" 选项。<br>3. 在确认弹窗中点击确认删除。<br>1. 在看板视图中点击 "Edit Board" 入口（如顶部设置栏或侧栏）。<br>2. 选择 "Delete Board"。<br>3. 确认删除。<br>1. 在看板页面点击标题旁的 "..." 或菜单按钮<br>2. 选择 "Delete" 或删除选项<br>3. 在确认对话框中确认删除<br>1. 打开删除确认对话框<br>2. 点击 "Cancel" 或关闭对话框 | 1. 侧栏显示看板管理菜单，包含 Delete Board 选项。<br>2. 弹出二次确认对话框，提示删除后果（如所有卡片和列表将被删除）。<br>3. 看板被删除，自动切换到该项目下的其他看板（若存在），侧栏中该看板消失。<br>1. Edit Board 菜单中包含 Delete Board 选项。<br>2. 二次确认弹窗出现。<br>3. 看板删除成功，侧栏同步更新。<br>1. 菜单展开并显示删除选项<br>2. 弹出确认删除对话框，提示删除后果<br>3. 看板被删除，页面跳转或提示删除成功<br>1. 对话框关闭<br>2. 看板未被删除，数据保持原样 | `docs/For_Users/board.md#Board additional options`: "If you want to edit or delete your board, open the ellipsis menu in the sidebar"<br>`docs/For_Users/board.md#Board permissions`: "Project manager: manage boards and add members"<br>`docs/For_Users/board.md#Board additional options`: Board additional options - Delete Board |
| 删除看板_反向 | for_users | 用户已登录且已进入某看板视图；当前用户具有 Project manager 权限。 用户已登录且当前位于看板页面，用户具有管理员权限 | 1. 侧栏点击看板省略号菜单，选择 Delete Board。<br>2. 在确认弹窗中点击 Cancel/关闭弹窗。<br>1. 以 Editor/Commenter/Viewer 角色登录。<br>2. 悬停侧栏看板名称查看菜单。<br>1. 删除看板<br>2. 尝试通过浏览器后退或历史记录访问该看板<br>1. 以普通成员身份登录<br>2. 尝试删除看板 | 1. 确认弹窗关闭。<br>2. 看板未被删除，所有数据保持原样，视图和侧栏无变化。<br>1. 省略号菜单不可见或菜单中不包含 Delete Board 选项。<br>2. 无法删除看板。<br>1. 页面提示看板不存在或无权访问<br>2. 无法查看已删除看板内容<br>1. 菜单中不显示删除选项，或删除按钮置灰<br>2. 尝试操作时提示权限不足 | `docs/For_Users/board.md#Board additional options`: "If you want to edit or delete your board, open the ellipsis menu in the sidebar"<br>`docs/For_Users/board.md#Board permissions`: "Project manager: manage boards and add members"<br>`docs/For_Users/board.md#Board additional options`: Board additional options - Delete Board |
