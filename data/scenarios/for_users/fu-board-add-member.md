# 添加看板成员
by: case_designer, case_prospector
功能点编码: fu-board-add-member

## 关联功能
- 编码: fu-board-add-member
- 模块: For Users
- 依赖前置功能点: fc-board-view

## 前置条件
用户已登录且当前位于看板页面
用户已登录，且已进入某个看板视图；当前用户具有 Project manager 权限（manage boards and add members）。

## 用例列表

### 添加已有项目成员到看板 [正向]
步骤:
1. 在看板视图顶部工具栏，点击 "Add User" 按钮。
2. 在弹出的成员列表中，勾选需要添加的项目成员。
3. 点击确认/保存按钮。

预期:
1. 弹出成员选择面板，仅展示已加入当前项目的成员。
2. 成员被勾选后，该成员在看板侧栏或成员区可见。
3. 成员能够在该看板上执行与其角色对应的操作（Editor/Commenter/Viewer）。

### 从看板侧栏菜单添加成员 [替代]
步骤:
1. 在侧边栏中悬停看板名称，点击出现的省略号菜单。
2. 选择 Add User / 添加成员选项。
3. 勾选成员并确认。

预期:
1. 侧栏弹出与顶部工具栏相同的成员选择面板。
2. 成员被成功添加后，在看板设置栏的成员数或成员列表中更新。

### 添加非项目成员时无权限添加 [边界]
步骤:
1. 点击 "Add User" 按钮。
2. 查看可选成员列表。

预期:
1. 成员列表仅显示已属于当前项目的用户。
2. 未加入项目的用户不可见或不可选（若要添加需先在项目层面邀请，不在本功能范围内）。

### 非 Project manager 尝试添加成员 [负向]
步骤:
1. 以 Editor/Commenter/Viewer 角色登录。
2. 进入看板视图，查看顶部工具栏或侧栏菜单。

预期:
1. "Add User" 按钮不可见或呈禁用状态。
2. 侧栏的省略号菜单中不包含添加成员选项。

### 通过搜索添加成员 [正向]
步骤:
1. 在看板顶部点击 "Add User" 按钮
2. 在搜索框输入目标用户邮箱或用户名关键词
3. 从下拉列表中选择匹配的用户
4. 确认用户被添加到看板

预期:
1. 弹出 "Add Member" 对话框
2. 输入时实时过滤用户列表
3. 点击用户后该用户出现在看板成员区
4. 被添加用户收到通知（如通知功能启用）

### 直接点击列表添加成员 [替代]
步骤:
1. 点击 "Add User" 按钮
2. 在不输入搜索词的情况下，直接滚动列表选择用户
3. 点击目标用户

预期:
1. 对话框展示所有可添加用户
2. 用户成功被添加

### 搜索不存在的用户 [边界]
步骤:
1. 打开 "Add Member" 对话框
2. 在搜索框输入不存在的用户邮箱

预期:
1. 搜索结果显示为空或提示 "No users found"
2. 无法添加不存在的用户

### 空搜索词后清空 [边界]
步骤:
1. 打开对话框并输入搜索词
2. 清空搜索框

预期:
1. 用户列表恢复显示全部可添加用户

### 重复添加同一成员 [负向]
步骤:
1. 添加某成员到看板
2. 再次打开 "Add Member" 对话框
3. 尝试再次添加同一成员

预期:
1. 该成员不在可添加列表中，或点击后提示已添加
2. 不会重复添加同一成员

## 来源依据
- `docs/For_Users/board.md#Board additional options`: "Add members to the board"
- `docs/For_Users/board.md#Board permissions`: "Project manager: manage boards and add members"
- `docs/For_Users/board.md#Board additional options`: "Each board comes with separate settings bar, in which (going from left to right) you can: ... 2. Add members to the board"
- `docs/For_Users/board.md#Board additional options`: Board additional options - Add User
- `依据实测观察`: Add Member 对话框含搜索框与可滚动用户列表，支持按用户名/邮箱过滤

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 添加看板成员_正向 | for_users | 用户已登录且当前位于看板页面 用户已登录，且已进入某个看板视图；当前用户具有 Project manager 权限（manage boards and add members）。 | 1. 在看板视图顶部工具栏，点击 "Add User" 按钮。<br>2. 在弹出的成员列表中，勾选需要添加的项目成员。<br>3. 点击确认/保存按钮。<br>1. 在侧边栏中悬停看板名称，点击出现的省略号菜单。<br>2. 选择 Add User / 添加成员选项。<br>3. 勾选成员并确认。<br>1. 在看板顶部点击 "Add User" 按钮<br>2. 在搜索框输入目标用户邮箱或用户名关键词<br>3. 从下拉列表中选择匹配的用户<br>4. 确认用户被添加到看板<br>1. 点击 "Add User" 按钮<br>2. 在不输入搜索词的情况下，直接滚动列表选择用户<br>3. 点击目标用户 | 1. 弹出成员选择面板，仅展示已加入当前项目的成员。<br>2. 成员被勾选后，该成员在看板侧栏或成员区可见。<br>3. 成员能够在该看板上执行与其角色对应的操作（Editor/Commenter/Viewer）。<br>1. 侧栏弹出与顶部工具栏相同的成员选择面板。<br>2. 成员被成功添加后，在看板设置栏的成员数或成员列表中更新。<br>1. 弹出 "Add Member" 对话框<br>2. 输入时实时过滤用户列表<br>3. 点击用户后该用户出现在看板成员区<br>4. 被添加用户收到通知（如通知功能启用）<br>1. 对话框展示所有可添加用户<br>2. 用户成功被添加 | `docs/For_Users/board.md#Board additional options`: "Add members to the board"<br>`docs/For_Users/board.md#Board permissions`: "Project manager: manage boards and add members"<br>`docs/For_Users/board.md#Board additional options`: "Each board comes with separate settings bar, in which (going from left to right) you can: ... 2. Add members to the board"<br>`docs/For_Users/board.md#Board additional options`: Board additional options - Add User |
| 添加看板成员_反向 | for_users | 用户已登录且当前位于看板页面 用户已登录，且已进入某个看板视图；当前用户具有 Project manager 权限（manage boards and add members）。 | 1. 点击 "Add User" 按钮。<br>2. 查看可选成员列表。<br>1. 以 Editor/Commenter/Viewer 角色登录。<br>2. 进入看板视图，查看顶部工具栏或侧栏菜单。<br>1. 打开 "Add Member" 对话框<br>2. 在搜索框输入不存在的用户邮箱<br>1. 打开对话框并输入搜索词<br>2. 清空搜索框<br>1. 添加某成员到看板<br>2. 再次打开 "Add Member" 对话框<br>3. 尝试再次添加同一成员 | 1. 成员列表仅显示已属于当前项目的用户。<br>2. 未加入项目的用户不可见或不可选（若要添加需先在项目层面邀请，不在本功能范围内）。<br>1. "Add User" 按钮不可见或呈禁用状态。<br>2. 侧栏的省略号菜单中不包含添加成员选项。<br>1. 搜索结果显示为空或提示 "No users found"<br>2. 无法添加不存在的用户<br>1. 用户列表恢复显示全部可添加用户<br>1. 该成员不在可添加列表中，或点击后提示已添加<br>2. 不会重复添加同一成员 | `docs/For_Users/board.md#Board additional options`: "Add members to the board"<br>`docs/For_Users/board.md#Board permissions`: "Project manager: manage boards and add members"<br>`docs/For_Users/board.md#Board additional options`: "Each board comes with separate settings bar, in which (going from left to right) you can: ... 2. Add members to the board"<br>`docs/For_Users/board.md#Board additional options`: Board additional options - Add User |
