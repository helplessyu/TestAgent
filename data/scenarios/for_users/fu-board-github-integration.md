# 设置 GitHub 集成
by: case_designer, case_prospector
功能点编码: fu-board-github-integration

## 关联功能
- 编码: fu-board-github-integration
- 模块: For Users
- 依赖前置功能点: fc-board-view

## 前置条件
用户已登录且已进入某看板视图；当前用户具有 Project manager 权限；系统支持 GitHub 集成功能（文档标注为 WIP）。
用户已登录并进入某个看板

## 用例列表

### 点击打开 GitHub 集成设置 [正向]
步骤:
1. 在看板视图顶部设置栏，点击 GitHub 图标/连接按钮。
2. 查看弹出的 GitHub 集成设置窗口。

预期:
1. 顶部设置栏显示 GitHub 图标按钮。
2. 点击后弹出 GitHub 集成配置窗口，包含连接仓库、授权等选项。
3. 窗口内容展示可用的集成配置项。

### 未登录 GitHub 时的集成 [边界]
步骤:
1. 点击 GitHub 集成按钮。
2. 查看是否需要跳转到 GitHub OAuth 授权页面。

预期:
1. 若用户未在系统中绑定 GitHub 账号，提示授权或跳转至 GitHub 登录/授权页面。
2. 授权成功后返回看板，集成状态更新为已连接。

### 无 Project manager 权限尝试设置 [负向]
步骤:
1. 以 Editor/Commenter/Viewer 角色登录。
2. 查看顶部设置栏。

预期:
1. GitHub 集成按钮不可见或呈禁用状态。
2. 无法打开集成设置窗口。

### 集成设置取消 [负向]
步骤:
1. 以 Project manager 角色点击 GitHub 集成按钮。
2. 在设置窗口中点击 Cancel/关闭按钮。

预期:
1. 设置窗口关闭。
2. 看板数据无任何变更，集成状态保持不变。

### 打开 GitHub 集成对话框并输入仓库 [正向]
步骤:
1. 在看板视图顶部，点击 "Not connected to GitHub" 图标
2. 在弹出的对话框中输入 GitHub 仓库路径（格式：Owner/Repo）
3. 点击 Save

预期:
1. 对话框关闭，看板标题旁图标状态变化（若功能完整则显示已连接）
2. 实测当前显示 "Not fully implemented"，保存行为待进一步确认

### 取消 GitHub 集成设置 [替代]
步骤:
1. 点击 "Not connected to GitHub" 图标打开对话框
2. 点击 Cancel 按钮

预期:
1. 对话框关闭，看板状态不变

### 输入无效仓库格式 [负向]
步骤:
1. 打开 GitHub 集成对话框
2. 输入不包含斜杠的无效字符串（如 "myrepo"）
3. 点击 Save

预期:
1. 系统提示格式错误，要求输入 Owner/Repo 格式

### 留空仓库名称保存 [负向]
步骤:
1. 打开 GitHub 集成对话框
2. 保持输入框为空
3. 点击 Save

预期:
1. 系统提示仓库名称不能为空

## 来源依据
- `docs/For_Users/board.md#Board additional options`: "Set up Github integration (WIP)."
- `docs/For_Users/board.md#Board additional options`: 涉及看板附加选项
- `依据实测观察`: 点击看板标题旁 GitHub 图标弹出 "Connect to GitHub [Not fully implemented]"，含仓库输入框和 Cancel/Save 按钮

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 设置 GitHub 集成_正向 | for_users | 用户已登录且已进入某看板视图；当前用户具有 Project manager 权限；系统支持 GitHub 集成功能（文档标注为 WIP）。 用户已登录并进入某个看板 | 1. 在看板视图顶部设置栏，点击 GitHub 图标/连接按钮。<br>2. 查看弹出的 GitHub 集成设置窗口。<br>1. 在看板视图顶部，点击 "Not connected to GitHub" 图标<br>2. 在弹出的对话框中输入 GitHub 仓库路径（格式：Owner/Repo）<br>3. 点击 Save<br>1. 点击 "Not connected to GitHub" 图标打开对话框<br>2. 点击 Cancel 按钮 | 1. 顶部设置栏显示 GitHub 图标按钮。<br>2. 点击后弹出 GitHub 集成配置窗口，包含连接仓库、授权等选项。<br>3. 窗口内容展示可用的集成配置项。<br>1. 对话框关闭，看板标题旁图标状态变化（若功能完整则显示已连接）<br>2. 实测当前显示 "Not fully implemented"，保存行为待进一步确认<br>1. 对话框关闭，看板状态不变 | `docs/For_Users/board.md#Board additional options`: "Set up Github integration (WIP)."<br>`docs/For_Users/board.md#Board additional options`: 涉及看板附加选项 |
| 设置 GitHub 集成_反向 | for_users | 用户已登录且已进入某看板视图；当前用户具有 Project manager 权限；系统支持 GitHub 集成功能（文档标注为 WIP）。 用户已登录并进入某个看板 | 1. 点击 GitHub 集成按钮。<br>2. 查看是否需要跳转到 GitHub OAuth 授权页面。<br>1. 以 Editor/Commenter/Viewer 角色登录。<br>2. 查看顶部设置栏。<br>1. 以 Project manager 角色点击 GitHub 集成按钮。<br>2. 在设置窗口中点击 Cancel/关闭按钮。<br>1. 打开 GitHub 集成对话框<br>2. 输入不包含斜杠的无效字符串（如 "myrepo"）<br>3. 点击 Save<br>1. 打开 GitHub 集成对话框<br>2. 保持输入框为空<br>3. 点击 Save | 1. 若用户未在系统中绑定 GitHub 账号，提示授权或跳转至 GitHub 登录/授权页面。<br>2. 授权成功后返回看板，集成状态更新为已连接。<br>1. GitHub 集成按钮不可见或呈禁用状态。<br>2. 无法打开集成设置窗口。<br>1. 设置窗口关闭。<br>2. 看板数据无任何变更，集成状态保持不变。<br>1. 系统提示格式错误，要求输入 Owner/Repo 格式<br>1. 系统提示仓库名称不能为空 | `docs/For_Users/board.md#Board additional options`: "Set up Github integration (WIP)."<br>`docs/For_Users/board.md#Board additional options`: 涉及看板附加选项 |
