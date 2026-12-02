# 在侧边栏编辑看板
by: case_designer, case_prospector
功能点编码: fu-sidebar-edit-board

## 关联功能
- 编码: fu-sidebar-edit-board
- 模块: For Users
- 依赖前置功能点: fc-account-local-login

## 前置条件
用户已登录，侧边栏可见
用户已登录，侧边栏可见，且用户具备编辑目标看板的权限。

## 用例列表

### 通过三点菜单编辑看板 [正向]
步骤:
1. 在侧边栏中，将鼠标悬停在目标看板名称上。
2. 点击出现的三点按钮（快捷菜单）。
3. 选择编辑/Edit Board 选项。
4. 修改看板名称或其他可编辑信息。
5. 确认保存。

预期:
1. 看板信息更新成功。
2. 侧边栏中该看板名称同步更新。

### 取消编辑操作 [替代]
步骤:
1. 打开编辑弹窗，修改内容后点击 Cancel 或关闭弹窗。

预期:
1. 看板信息未发生变更。

### 无权限用户尝试编辑 [负向]
步骤:
1. 以仅查看权限的用户身份悬停看板名称。

预期:
1. 不出现三点快捷菜单，或菜单中无编辑选项。

### 编辑时清空看板名称 [边界]
步骤:
1. 在编辑弹窗中删除看板名称的全部内容。
2. 尝试保存。

预期:
1. 系统拒绝保存空名称，提示必填。

### 点击 Edit Board 修改看板 [正向]
步骤:
1. 在侧边栏中，将鼠标悬停在某个看板名称上
2. 点击出现的 "Edit Board" (铅笔/ellipsis) 图标
3. 在弹出的菜单/弹窗中修改看板名称
4. 确认保存

预期:
1. 编辑图标在悬停时可见
2. 出现编辑菜单或弹窗
3. 新名称被保存
4. 侧边栏中看板名称更新

## 来源依据
- `docs/For_Users/sidebar.md#Sidebar`: "You can edit project/board within sidebar using a three-dot menu (see project and board)."
- `依据通用经验`: 取消操作、无权限保护、空名称校验。
- `docs/For_Users/sidebar.md#Sidebar`: "Hover over a board name and click the Edit Board icon to rename it"
- `依据实测观察`: 侧边栏中看板旁有 Edit Board 按钮

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 在侧边栏编辑看板_正向 | for_users | 用户已登录，侧边栏可见 用户已登录，侧边栏可见，且用户具备编辑目标看板的权限。 | 1. 在侧边栏中，将鼠标悬停在目标看板名称上。<br>2. 点击出现的三点按钮（快捷菜单）。<br>3. 选择编辑/Edit Board 选项。<br>4. 修改看板名称或其他可编辑信息。<br>5. 确认保存。<br>1. 打开编辑弹窗，修改内容后点击 Cancel 或关闭弹窗。<br>1. 在侧边栏中，将鼠标悬停在某个看板名称上<br>2. 点击出现的 "Edit Board" (铅笔/ellipsis) 图标<br>3. 在弹出的菜单/弹窗中修改看板名称<br>4. 确认保存 | 1. 看板信息更新成功。<br>2. 侧边栏中该看板名称同步更新。<br>1. 看板信息未发生变更。<br>1. 编辑图标在悬停时可见<br>2. 出现编辑菜单或弹窗<br>3. 新名称被保存<br>4. 侧边栏中看板名称更新 | `docs/For_Users/sidebar.md#Sidebar`: "You can edit project/board within sidebar using a three-dot menu (see project and board)."<br>`docs/For_Users/sidebar.md#Sidebar`: "Hover over a board name and click the Edit Board icon to rename it"<br>`依据通用经验`: 取消操作、无权限保护、空名称校验。 |
| 在侧边栏编辑看板_反向 | for_users | 用户已登录，侧边栏可见 用户已登录，侧边栏可见，且用户具备编辑目标看板的权限。 | 1. 以仅查看权限的用户身份悬停看板名称。<br>1. 在编辑弹窗中删除看板名称的全部内容。<br>2. 尝试保存。 | 1. 不出现三点快捷菜单，或菜单中无编辑选项。<br>1. 系统拒绝保存空名称，提示必填。 | `docs/For_Users/sidebar.md#Sidebar`: "You can edit project/board within sidebar using a three-dot menu (see project and board)."<br>`docs/For_Users/sidebar.md#Sidebar`: "Hover over a board name and click the Edit Board icon to rename it"<br>`依据通用经验`: 取消操作、无权限保护、空名称校验。 |
