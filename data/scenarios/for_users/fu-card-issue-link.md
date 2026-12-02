# 添加 GitHub Issue/PR 链接
by: case_designer, case_prospector
功能点编码: fu-card-issue-link

## 关联功能
- 编码: fu-card-issue-link
- 模块: For Users
- 依赖前置功能点: fc-board-view, fu-list-create, fc-card-open-detail

## 前置条件
用户已登录并进入看板视图，卡片详情已打开，描述或评论处于编辑状态。
用户已登录，已进入看板并存在卡片

## 用例列表

### 使用 #number 格式添加 Issue 链接 [正向]
步骤:
1. 打开卡片详情，进入 Description 或 Comments 编辑状态
2. 在文本编辑器中输入 "#1"
3. 保存描述或评论

预期:
1. 进入编辑状态
2. 内容被输入
3. 保存成功，"#1" 被渲染为指向对应 GitHub Issue 的可点击链接

### 使用 GH-number 格式 [替代]
步骤:
1. 进入 Description 编辑状态
2. 输入 "GH-1"
3. 保存描述

预期:
1. 进入编辑状态
2. 内容被输入
3. 保存成功，"GH-1" 被渲染为 GitHub Issue 链接

### 使用 user/repo#number 格式 [替代]
步骤:
1. 进入 Description 编辑状态
2. 输入 "RARgames/4gaboards#1"
3. 保存描述

预期:
1. 进入编辑状态
2. 内容被输入
3. 保存成功，内容被渲染为指向指定仓库 Issue 的链接

### 使用 fork#number 格式 [替代]
步骤:
1. 进入 Description 编辑状态
2. 输入 "samplefork#1"
3. 保存描述

预期:
1. 进入编辑状态
2. 内容被输入
3. 保存成功，内容被渲染为指向指定 fork Issue 的链接

### 点击 Issue 链接按钮添加 [替代]
步骤:
1. 进入 Description 编辑状态
2. 点击工具栏中的 "Add issue link" 按钮
3. 输入 Issue 或 PR 编号
4. 确认添加

预期:
1. 进入编辑状态
2. 弹出输入框
3. 编号被输入
4. 链接被插入到编辑器中

### 输入不存在的 Issue 号 [边界]
步骤:
1. 进入 Description 编辑状态
2. 输入 "#99999"
3. 保存描述

预期:
1. 进入编辑状态
2. 内容被输入
3. 保存成功，链接被渲染但指向不存在的 Issue（点击后 404）

### 无效格式 [负向]
步骤:
1. 进入 Description 编辑状态
2. 输入非法格式，例如 "#abc"
3. 保存描述

预期:
1. 进入编辑状态
2. 内容被输入
3. 保存成功，"#abc" 未被识别为 Issue 链接，以纯文本显示

### 添加 GitHub Issue/PR 链接 [正向]
步骤:
1. 执行 添加 GitHub Issue/PR 链接 操作

预期:
1. 添加 GitHub Issue/PR 链接 成功完成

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
- `docs/For_Users/card.md#Text editor`: "Add issue link - with this feature you create a link from card to GitHub issue or pull request. Some ways to do it: click the add issue button and type issue or PR number or write: #(number of the issue), e.g. `#1`."
- `docs/For_Users/card.md#Text editor`: "instead of hashtag you can use: GH-(number), e.g. `GH-1`"
- `docs/For_Users/card.md#Text editor`: "to link issue or PR in fork use: (fork name)#(issue number), e.g. `samplefork#1`"
- `docs/For_Users/card.md#Text editor`: "to link issue or PR in specific repository use:(username or organization name)/(repository name)#(issue number), e.g. `RARgames/4gaboards#1`"
- `docs/For_Users/card.md#Text editor`: 功能点来源

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 添加 GitHub Issue/PR 链接_正向 | for_users | 用户已登录并进入看板视图，卡片详情已打开，描述或评论处于编辑状态。 用户已登录，已进入看板并存在卡片 | 1. 打开卡片详情，进入 Description 或 Comments 编辑状态<br>2. 在文本编辑器中输入 "#1"<br>3. 保存描述或评论<br>1. 进入 Description 编辑状态<br>2. 输入 "GH-1"<br>3. 保存描述<br>1. 进入 Description 编辑状态<br>2. 输入 "RARgames/4gaboards#1"<br>3. 保存描述<br>1. 进入 Description 编辑状态<br>2. 输入 "samplefork#1"<br>3. 保存描述<br>1. 进入 Description 编辑状态<br>2. 点击工具栏中的 "Add issue link" 按钮<br>3. 输入 Issue 或 PR 编号<br>4. 确认添加<br>1. 执行 添加 GitHub Issue/PR 链接 操作<br>1. 通过菜单/快捷键等其他方式执行相同操作 | 1. 进入编辑状态<br>2. 内容被输入<br>3. 保存成功，"#1" 被渲染为指向对应 GitHub Issue 的可点击链接<br>1. 进入编辑状态<br>2. 内容被输入<br>3. 保存成功，"GH-1" 被渲染为 GitHub Issue 链接<br>1. 进入编辑状态<br>2. 内容被输入<br>3. 保存成功，内容被渲染为指向指定仓库 Issue 的链接<br>1. 进入编辑状态<br>2. 内容被输入<br>3. 保存成功，内容被渲染为指向指定 fork Issue 的链接<br>1. 进入编辑状态<br>2. 弹出输入框<br>3. 编号被输入<br>4. 链接被插入到编辑器中<br>1. 添加 GitHub Issue/PR 链接 成功完成<br>1. 操作成功完成 | `docs/For_Users/card.md#Text editor`: "Add issue link - with this feature you create a link from card to GitHub issue or pull request. Some ways to do it: click the add issue button and type issue or PR number or write: #(number of the issue), e.g. `#1`."<br>`docs/For_Users/card.md#Text editor`: "instead of hashtag you can use: GH-(number), e.g. `GH-1`"<br>`docs/For_Users/card.md#Text editor`: "to link issue or PR in fork use: (fork name)#(issue number), e.g. `samplefork#1`"<br>`docs/For_Users/card.md#Text editor`: "to link issue or PR in specific repository use:(username or organization name)/(repository name)#(issue number), e.g. `RARgames/4gaboards#1`"<br>`docs/For_Users/card.md#Text editor`: 功能点来源 |
| 添加 GitHub Issue/PR 链接_反向 | for_users | 用户已登录并进入看板视图，卡片详情已打开，描述或评论处于编辑状态。 用户已登录，已进入看板并存在卡片 | 1. 进入 Description 编辑状态<br>2. 输入 "#99999"<br>3. 保存描述<br>1. 进入 Description 编辑状态<br>2. 输入非法格式，例如 "#abc"<br>3. 保存描述<br>1. 输入无效数据<br>2. 提交<br>1. 断开网络<br>2. 执行操作<br>1. 未登录状态下直接访问功能入口 | 1. 进入编辑状态<br>2. 内容被输入<br>3. 保存成功，链接被渲染但指向不存在的 Issue（点击后 404）<br>1. 进入编辑状态<br>2. 内容被输入<br>3. 保存成功，"#abc" 未被识别为 Issue 链接，以纯文本显示<br>1. 提示输入无效<br>1. 提示网络异常<br>2. 操作未生效<br>1. 重定向到登录页 | `docs/For_Users/card.md#Text editor`: "Add issue link - with this feature you create a link from card to GitHub issue or pull request. Some ways to do it: click the add issue button and type issue or PR number or write: #(number of the issue), e.g. `#1`."<br>`docs/For_Users/card.md#Text editor`: "instead of hashtag you can use: GH-(number), e.g. `GH-1`"<br>`docs/For_Users/card.md#Text editor`: "to link issue or PR in fork use: (fork name)#(issue number), e.g. `samplefork#1`"<br>`docs/For_Users/card.md#Text editor`: "to link issue or PR in specific repository use:(username or organization name)/(repository name)#(issue number), e.g. `RARgames/4gaboards#1`"<br>`docs/For_Users/card.md#Text editor`: 功能点来源 |
