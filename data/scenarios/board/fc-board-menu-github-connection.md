# 编辑 GitHub 连接
by: case_designer, case_prospector
功能点编码: fc-board-menu-github-connection

## 关联功能
- 编码: fc-board-menu-github-connection
- 模块: board
- 依赖前置功能点: fc-board-view

## 前置条件
用户已登录并已进入看板；用户在看板中的权限为 Project manager。
用户已登录并进入看板主界面，具有编辑看板的权限。

## 用例列表

### 配置 GitHub 仓库连接 [正向]
步骤:
1. 点击看板菜单中的 "Edit GitHub Connection"
2. 在弹窗中输入或选择目标 GitHub 仓库地址
3. 完成 OAuth 授权或 Token 验证
4. 保存连接

预期:
1. 弹窗中授权流程正常完成
2. 保存后看板设置栏显示已连接的仓库名或状态
3. 可进行 Issue/Commit 关联等后续操作

### 断开 GitHub 连接 [替代]
步骤:
1. 打开已配置 GitHub 连接的看板
2. 点击 "Edit GitHub Connection"
3. 在弹窗中点击断开/移除连接
4. 确认操作

预期:
1. 连接状态被清除
2. 看板设置栏不再显示 GitHub 仓库信息
3. 后续无法再通过该看板同步 GitHub 数据

### 配置无效仓库地址 [边界]
步骤:
1. 点击 "Edit GitHub Connection"
2. 输入不存在的仓库地址或无权访问的私有仓库
3. 尝试保存

预期:
1. 系统提示验证失败，如"仓库不存在"或"无访问权限"
2. 连接未被保存
3. 看板保持原有连接状态（若有）或无连接状态

### 非管理员尝试编辑连接 [负向]
步骤:
1. 以 Editor/Commenter/Viewer 权限进入看板
2. 尝试查找或点击 "Edit GitHub Connection"

预期:
1. 菜单项不可见或处于禁用状态
2. 若通过接口直接调用，返回 403 禁止访问

### 通过 Edit Board 菜单编辑 GitHub 连接 [正向]
步骤:
1. 在看板主界面点击 "Edit Board" 按钮
2. 在弹出的菜单中点击 "Edit GitHub Connection"

预期:
1. 弹出 "Rename Board" 菜单对话框
2. 弹出 GitHub 连接配置对话框或跳转至配置页面
3. 显示当前 GitHub 连接状态（如 "Not connected to GitHub"）

### 连接 GitHub 仓库 [替代]
步骤:
1. 点击 "Edit Board" 按钮
2. 点击 "Edit GitHub Connection"
3. 在配置界面中输入 GitHub 仓库信息
4. 保存配置

预期:
1. 弹出菜单对话框
2. 弹出 GitHub 连接配置界面
3. 显示仓库输入字段和授权选项
4. 看板标题旁显示已连接 GitHub 图标

### 断开 GitHub 连接 [边界]
步骤:
1. 看板已连接 GitHub 仓库
2. 点击 "Edit Board" 按钮
3. 点击 "Edit GitHub Connection"
4. 在配置界面中断开连接

预期:
1. 弹出 GitHub 连接配置界面
2. 显示当前已连接的仓库信息
3. 断开连接后，看板标题旁显示 "Not connected to GitHub"

### 无权限编辑 GitHub 连接 [负向]
步骤:
1. 以只读或评论者身份进入看板
2. 尝试点击 "Edit Board" 按钮或 "Edit GitHub Connection"

预期:
1. "Edit Board" 按钮不可见或禁用
2. 用户无法访问 GitHub 连接配置功能

## 来源依据
- `docs/For_Users/board.md#Board additional options`: Set up Github integration (WIP).
- `docs/For_Users/board.md#Board permissions`: Project manager: manage boards and add members
- `依据通用经验`: GitHub 连接无效地址验证与非管理员权限异常
- `依据实测观察`: 实测观察到在 "Edit Board" 菜单中存在 "Edit GitHub Connection" 选项，看板标题旁显示 "Not connected to GitHub" 图标，表明当前未连接 GitHub 仓库。

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 编辑 GitHub 连接_正向 | board | 用户已登录并已进入看板；用户在看板中的权限为 Project manager。 用户已登录并进入看板主界面，具有编辑看板的权限。 | 1. 点击看板菜单中的 "Edit GitHub Connection"<br>2. 在弹窗中输入或选择目标 GitHub 仓库地址<br>3. 完成 OAuth 授权或 Token 验证<br>4. 保存连接<br>1. 打开已配置 GitHub 连接的看板<br>2. 点击 "Edit GitHub Connection"<br>3. 在弹窗中点击断开/移除连接<br>4. 确认操作<br>1. 在看板主界面点击 "Edit Board" 按钮<br>2. 在弹出的菜单中点击 "Edit GitHub Connection"<br>1. 点击 "Edit Board" 按钮<br>2. 点击 "Edit GitHub Connection"<br>3. 在配置界面中输入 GitHub 仓库信息<br>4. 保存配置 | 1. 弹窗中授权流程正常完成<br>2. 保存后看板设置栏显示已连接的仓库名或状态<br>3. 可进行 Issue/Commit 关联等后续操作<br>1. 连接状态被清除<br>2. 看板设置栏不再显示 GitHub 仓库信息<br>3. 后续无法再通过该看板同步 GitHub 数据<br>1. 弹出 "Rename Board" 菜单对话框<br>2. 弹出 GitHub 连接配置对话框或跳转至配置页面<br>3. 显示当前 GitHub 连接状态（如 "Not connected to GitHub"）<br>1. 弹出菜单对话框<br>2. 弹出 GitHub 连接配置界面<br>3. 显示仓库输入字段和授权选项<br>4. 看板标题旁显示已连接 GitHub 图标 | `docs/For_Users/board.md#Board additional options`: Set up Github integration (WIP).<br>`docs/For_Users/board.md#Board permissions`: Project manager: manage boards and add members<br>`依据通用经验`: GitHub 连接无效地址验证与非管理员权限异常 |
| 编辑 GitHub 连接_反向 | board | 用户已登录并已进入看板；用户在看板中的权限为 Project manager。 用户已登录并进入看板主界面，具有编辑看板的权限。 | 1. 点击 "Edit GitHub Connection"<br>2. 输入不存在的仓库地址或无权访问的私有仓库<br>3. 尝试保存<br>1. 以 Editor/Commenter/Viewer 权限进入看板<br>2. 尝试查找或点击 "Edit GitHub Connection"<br>1. 看板已连接 GitHub 仓库<br>2. 点击 "Edit Board" 按钮<br>3. 点击 "Edit GitHub Connection"<br>4. 在配置界面中断开连接<br>1. 以只读或评论者身份进入看板<br>2. 尝试点击 "Edit Board" 按钮或 "Edit GitHub Connection" | 1. 系统提示验证失败，如"仓库不存在"或"无访问权限"<br>2. 连接未被保存<br>3. 看板保持原有连接状态（若有）或无连接状态<br>1. 菜单项不可见或处于禁用状态<br>2. 若通过接口直接调用，返回 403 禁止访问<br>1. 弹出 GitHub 连接配置界面<br>2. 显示当前已连接的仓库信息<br>3. 断开连接后，看板标题旁显示 "Not connected to GitHub"<br>1. "Edit Board" 按钮不可见或禁用<br>2. 用户无法访问 GitHub 连接配置功能 | `docs/For_Users/board.md#Board additional options`: Set up Github integration (WIP).<br>`docs/For_Users/board.md#Board permissions`: Project manager: manage boards and add members<br>`依据通用经验`: GitHub 连接无效地址验证与非管理员权限异常 |
