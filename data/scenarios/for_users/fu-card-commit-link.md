# 添加 Commit 链接
by: case_designer, case_prospector
功能点编码: fu-card-commit-link

## 关联功能
- 编码: fu-card-commit-link
- 模块: For Users
- 依赖前置功能点: fc-board-view, fu-list-create, fc-card-open-detail

## 前置条件
用户已登录并进入看板视图，卡片详情已打开，描述或评论处于编辑状态。
用户已登录，已进入看板并存在卡片

## 用例列表

### 输入完整 commit hash 添加链接 [正向]
步骤:
1. 打开卡片详情，进入 Description 或 Comments 的编辑状态
2. 在文本编辑器中输入完整的 commit hash，例如 "1d7e95e8d496564ac5f69a06db60df79a6a585c4"
3. 保存描述或评论

预期:
1. 进入编辑状态
2. hash 被输入
3. 保存成功，commit hash 被渲染为可点击的链接

### 输入 fork@commit hash 格式 [替代]
步骤:
1. 进入 Description 编辑状态
2. 输入 "samplefork@1d7e95e8d496564ac5f69a06db60df79a6a585c4"
3. 保存描述

预期:
1. 进入编辑状态
2. 内容被输入
3. 保存成功，内容被渲染为指向指定 fork 的 commit 链接

### 输入 user/repo@commit hash 格式 [替代]
步骤:
1. 进入 Description 编辑状态
2. 输入 "RARgames/4gaBoards@1d7e95e8d496564ac5f69a06db60df79a6a585c4"
3. 保存描述

预期:
1. 进入编辑状态
2. 内容被输入
3. 保存成功，内容被渲染为指向指定仓库的 commit 链接

### 粘贴 commit 链接 [替代]
步骤:
1. 进入 Description 编辑状态
2. 从剪贴板粘贴一个 commit 链接
3. 保存描述

预期:
1. 进入编辑状态
2. 链接被粘贴
3. 保存成功，链接被正确渲染

### 输入部分 hash [边界]
步骤:
1. 进入 Description 编辑状态
2. 输入不完整的 commit hash，例如 "1d7e95e"
3. 保存描述

预期:
1. 进入编辑状态
2. 内容被输入
3. 保存成功，不完整 hash 未被识别为链接，以纯文本显示

### 输入无效 hash 格式 [负向]
步骤:
1. 进入 Description 编辑状态
2. 输入包含非法字符的字符串，例如 "1d7e95e8!@#"
3. 保存描述

预期:
1. 进入编辑状态
2. 内容被输入
3. 保存成功，无效内容未被识别为 commit 链接，以纯文本显示

### 添加 Commit 链接 [正向]
步骤:
1. 执行 添加 Commit 链接 操作

预期:
1. 添加 Commit 链接 成功完成

### 通过其他入口操作 [替代]
步骤:
1. 通过菜单/快捷键等其他方式执行相同操作

预期:
1. 操作成功完成

### 无效输入 [负向]
步骤:
1. 输入无效数据
2. 提交

预期:
1. 提示输入无效

### 网络中断时操作 [边界]
步骤:
1. 断开网络
2. 执行操作

预期:
1. 提示网络异常
2. 操作未生效

### 未登录访问 [负向]
步骤:
1. 未登录状态下直接访问功能入口

预期:
1. 重定向到登录页

## 来源依据
- `docs/For_Users/card.md#Text editor`: "Add commit link - type: to link commit use (commit hash), e.g. `1d7e95e8d496564ac5f69a06db60df79a6a585c4`"
- `docs/For_Users/card.md#Text editor`: "to link commit in fork use (fork name)@(commit hash), e.g. `samplefork@1d7e95e8d496564ac5f69a06db60df79a6a585c4`"
- `docs/For_Users/card.md#Text editor`: "to link commit in repository use (username)/(repository name)@(commit hash), e.g. `RARgames/4gaBoards@1d7e95e8d496564ac5f69a06db60df79a6a585c4`"
- `docs/For_Users/card.md#Text editor`: "Alternatively you can paste links to link commit..."
- `docs/For_Users/card.md#Text editor`: 功能点来源

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 添加 Commit 链接_正向 | for_users | 用户已登录并进入看板视图，卡片详情已打开，描述或评论处于编辑状态。 用户已登录，已进入看板并存在卡片 | 1. 打开卡片详情，进入 Description 或 Comments 的编辑状态<br>2. 在文本编辑器中输入完整的 commit hash，例如 "1d7e95e8d496564ac5f69a06db60df79a6a585c4"<br>3. 保存描述或评论<br>1. 进入 Description 编辑状态<br>2. 输入 "samplefork@1d7e95e8d496564ac5f69a06db60df79a6a585c4"<br>3. 保存描述<br>1. 进入 Description 编辑状态<br>2. 输入 "RARgames/4gaBoards@1d7e95e8d496564ac5f69a06db60df79a6a585c4"<br>3. 保存描述<br>1. 进入 Description 编辑状态<br>2. 从剪贴板粘贴一个 commit 链接<br>3. 保存描述<br>1. 执行 添加 Commit 链接 操作<br>1. 通过菜单/快捷键等其他方式执行相同操作 | 1. 进入编辑状态<br>2. hash 被输入<br>3. 保存成功，commit hash 被渲染为可点击的链接<br>1. 进入编辑状态<br>2. 内容被输入<br>3. 保存成功，内容被渲染为指向指定 fork 的 commit 链接<br>1. 进入编辑状态<br>2. 内容被输入<br>3. 保存成功，内容被渲染为指向指定仓库的 commit 链接<br>1. 进入编辑状态<br>2. 链接被粘贴<br>3. 保存成功，链接被正确渲染<br>1. 添加 Commit 链接 成功完成<br>1. 操作成功完成 | `docs/For_Users/card.md#Text editor`: "Add commit link - type: to link commit use (commit hash), e.g. `1d7e95e8d496564ac5f69a06db60df79a6a585c4`"<br>`docs/For_Users/card.md#Text editor`: "to link commit in fork use (fork name)@(commit hash), e.g. `samplefork@1d7e95e8d496564ac5f69a06db60df79a6a585c4`"<br>`docs/For_Users/card.md#Text editor`: "to link commit in repository use (username)/(repository name)@(commit hash), e.g. `RARgames/4gaBoards@1d7e95e8d496564ac5f69a06db60df79a6a585c4`"<br>`docs/For_Users/card.md#Text editor`: "Alternatively you can paste links to link commit..."<br>`docs/For_Users/card.md#Text editor`: 功能点来源 |
| 添加 Commit 链接_反向 | for_users | 用户已登录并进入看板视图，卡片详情已打开，描述或评论处于编辑状态。 用户已登录，已进入看板并存在卡片 | 1. 进入 Description 编辑状态<br>2. 输入不完整的 commit hash，例如 "1d7e95e"<br>3. 保存描述<br>1. 进入 Description 编辑状态<br>2. 输入包含非法字符的字符串，例如 "1d7e95e8!@#"<br>3. 保存描述<br>1. 输入无效数据<br>2. 提交<br>1. 断开网络<br>2. 执行操作<br>1. 未登录状态下直接访问功能入口 | 1. 进入编辑状态<br>2. 内容被输入<br>3. 保存成功，不完整 hash 未被识别为链接，以纯文本显示<br>1. 进入编辑状态<br>2. 内容被输入<br>3. 保存成功，无效内容未被识别为 commit 链接，以纯文本显示<br>1. 提示输入无效<br>1. 提示网络异常<br>2. 操作未生效<br>1. 重定向到登录页 | `docs/For_Users/card.md#Text editor`: "Add commit link - type: to link commit use (commit hash), e.g. `1d7e95e8d496564ac5f69a06db60df79a6a585c4`"<br>`docs/For_Users/card.md#Text editor`: "to link commit in fork use (fork name)@(commit hash), e.g. `samplefork@1d7e95e8d496564ac5f69a06db60df79a6a585c4`"<br>`docs/For_Users/card.md#Text editor`: "to link commit in repository use (username)/(repository name)@(commit hash), e.g. `RARgames/4gaBoards@1d7e95e8d496564ac5f69a06db60df79a6a585c4`"<br>`docs/For_Users/card.md#Text editor`: "Alternatively you can paste links to link commit..."<br>`docs/For_Users/card.md#Text editor`: 功能点来源 |
