# 重命名看板
by: case_designer, case_prospector
功能点编码: fu-board-rename

## 关联功能
- 编码: fu-board-rename
- 模块: For Users
- 依赖前置功能点: fc-board-view

## 前置条件
用户已登录且已进入某看板视图；当前用户具有 Project manager 权限。
用户已登录且当前位于看板页面，用户具有管理员或编辑权限

## 用例列表

### 通过侧栏菜单重命名看板 [正向]
步骤:
1. 在侧栏悬停目标看板名称，点击出现的省略号菜单。
2. 选择 "Rename Board" 选项。
3. 在输入框中输入新名称。
4. 按 Enter 或点击保存按钮确认。

预期:
1. 侧栏显示看板管理菜单，包含 Rename Board 选项。
2. 名称输入框弹出，原名称预填充。
3. 新名称保存后，侧栏和看板视图顶部同步更新显示新名称。

### 在看板视图内重命名 [替代]
步骤:
1. 在看板视图顶部或设置栏点击看板当前名称（若为可编辑状态）。
2. 输入新名称并确认。

预期:
1. 看板名称区域变为可编辑输入框。
2. 保存后名称在看板各处同步更新。

### 重命名为空名称 [边界]
步骤:
1. 选择 Rename Board。
2. 清空输入框内容。
3. 按 Enter 或点击保存。

预期:
1. 输入框提示 "Board name is required" 或不允许提交空值。
2. 看板名称保持原样，未被修改。

### 重命名超长名称 [边界]
步骤:
1. 选择 Rename Board。
2. 输入超出系统限制长度（如 255+ 字符）的名称。
3. 确认保存。

预期:
1. 输入框限制最大字符数，或提交后提示名称过长。
2. 看板名称未被非法保存。

### 非 Project manager 尝试重命名 [负向]
步骤:
1. 以 Editor/Commenter/Viewer 角色登录。
2. 悬停侧栏看板名称查看菜单。

预期:
1. 省略号菜单不可见或菜单中不包含 Rename Board 选项。
2. 无法触发重命名操作。

### 通过菜单重命名 [正向]
步骤:
1. 在看板页面点击标题旁的 "..." 或菜单按钮
2. 选择 "Rename" 或重命名选项
3. 输入新的看板名称
4. 确认保存

预期:
1. 菜单展开并显示重命名选项
2. 标题变为可编辑状态或弹出编辑框
3. 新名称保存成功，页面标题更新

### 直接点击标题重命名 [替代]
步骤:
1. 直接点击看板标题文本
2. 标题变为可编辑输入框
3. 修改名称后按回车或点击外部保存

预期:
1. 标题区域变为可编辑状态
2. 输入新名称后自动保存或显示保存按钮

### 重命名为空名称 [边界] （来自 case_prospector）
步骤:
1. 进入重命名编辑状态
2. 清空所有字符
3. 尝试保存

预期:
1. 系统阻止保存空名称，提示必填
2. 或自动恢复为原名称

### 重命名为超长名称 [边界]
步骤:
1. 进入重命名编辑状态
2. 输入超过系统限制长度的名称
3. 尝试保存

预期:
1. 输入框限制长度，或保存时提示名称过长
2. 无法保存超长名称

### 重命名为已存在的其他看板名称 [负向]
步骤:
1. 将看板A重命名为与看板B相同的名称

预期:
1. 系统提示名称已存在，或允许重复名称（依实现而定）
2. 重命名操作被拒绝或给出警告

## 来源依据
- `docs/For_Users/board.md#Board additional options`: "If you want to edit or delete your board, open the ellipsis menu in the sidebar"
- `docs/For_Users/board.md#Board permissions`: "Project manager: manage boards and add members"
- `docs/For_Users/board.md#Board additional options`: Board additional options - Rename Board
- `依据实测观察`: 看板标题旁有菜单按钮，支持重命名操作

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 重命名看板_正向 | for_users | 用户已登录且已进入某看板视图；当前用户具有 Project manager 权限。 用户已登录且当前位于看板页面，用户具有管理员或编辑权限 | 1. 在侧栏悬停目标看板名称，点击出现的省略号菜单。<br>2. 选择 "Rename Board" 选项。<br>3. 在输入框中输入新名称。<br>4. 按 Enter 或点击保存按钮确认。<br>1. 在看板视图顶部或设置栏点击看板当前名称（若为可编辑状态）。<br>2. 输入新名称并确认。<br>1. 在看板页面点击标题旁的 "..." 或菜单按钮<br>2. 选择 "Rename" 或重命名选项<br>3. 输入新的看板名称<br>4. 确认保存<br>1. 直接点击看板标题文本<br>2. 标题变为可编辑输入框<br>3. 修改名称后按回车或点击外部保存 | 1. 侧栏显示看板管理菜单，包含 Rename Board 选项。<br>2. 名称输入框弹出，原名称预填充。<br>3. 新名称保存后，侧栏和看板视图顶部同步更新显示新名称。<br>1. 看板名称区域变为可编辑输入框。<br>2. 保存后名称在看板各处同步更新。<br>1. 菜单展开并显示重命名选项<br>2. 标题变为可编辑状态或弹出编辑框<br>3. 新名称保存成功，页面标题更新<br>1. 标题区域变为可编辑状态<br>2. 输入新名称后自动保存或显示保存按钮 | `docs/For_Users/board.md#Board additional options`: "If you want to edit or delete your board, open the ellipsis menu in the sidebar"<br>`docs/For_Users/board.md#Board permissions`: "Project manager: manage boards and add members"<br>`docs/For_Users/board.md#Board additional options`: Board additional options - Rename Board |
| 重命名看板_反向 | for_users | 用户已登录且已进入某看板视图；当前用户具有 Project manager 权限。 用户已登录且当前位于看板页面，用户具有管理员或编辑权限 | 1. 选择 Rename Board。<br>2. 清空输入框内容。<br>3. 按 Enter 或点击保存。<br>1. 选择 Rename Board。<br>2. 输入超出系统限制长度（如 255+ 字符）的名称。<br>3. 确认保存。<br>1. 以 Editor/Commenter/Viewer 角色登录。<br>2. 悬停侧栏看板名称查看菜单。<br>1. 进入重命名编辑状态<br>2. 清空所有字符<br>3. 尝试保存<br>1. 进入重命名编辑状态<br>2. 输入超过系统限制长度的名称<br>3. 尝试保存<br>1. 将看板A重命名为与看板B相同的名称 | 1. 输入框提示 "Board name is required" 或不允许提交空值。<br>2. 看板名称保持原样，未被修改。<br>1. 输入框限制最大字符数，或提交后提示名称过长。<br>2. 看板名称未被非法保存。<br>1. 省略号菜单不可见或菜单中不包含 Rename Board 选项。<br>2. 无法触发重命名操作。<br>1. 系统阻止保存空名称，提示必填<br>2. 或自动恢复为原名称<br>1. 输入框限制长度，或保存时提示名称过长<br>2. 无法保存超长名称<br>1. 系统提示名称已存在，或允许重复名称（依实现而定）<br>2. 重命名操作被拒绝或给出警告 | `docs/For_Users/board.md#Board additional options`: "If you want to edit or delete your board, open the ellipsis menu in the sidebar"<br>`docs/For_Users/board.md#Board permissions`: "Project manager: manage boards and add members"<br>`docs/For_Users/board.md#Board additional options`: Board additional options - Rename Board |
