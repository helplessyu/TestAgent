# 添加 @mention 用户提及
by: case_designer, case_prospector
功能点编码: fu-card-mention

## 关联功能
- 编码: fu-card-mention
- 模块: For Users
- 依赖前置功能点: fc-board-view, fu-list-create, fc-card-open-detail

## 前置条件
用户已登录并进入看板视图，卡片详情已打开，描述或评论处于编辑状态。
用户已登录，已进入看板并存在卡片

## 用例列表

### 使用 @username 格式提及用户 [正向]
步骤:
1. 打开卡片详情，进入 Description 或 Comments 编辑状态
2. 在文本编辑器中输入 "@RARgames"
3. 保存描述或评论

预期:
1. 进入编辑状态
2. 内容被输入
3. 保存成功，"@RARgames" 被渲染为指向该用户资料的可点击链接

### 粘贴用户链接 [替代]
步骤:
1. 进入 Description 编辑状态
2. 从剪贴板粘贴一个 GitHub 用户主页链接
3. 保存描述

预期:
1. 进入编辑状态
2. 链接被粘贴
3. 保存成功，链接被正确渲染

### 提及不存在的用户 [边界]
步骤:
1. 进入 Description 编辑状态
2. 输入 "@nonexistentuser123"
3. 保存描述

预期:
1. 进入编辑状态
2. 内容被输入
3. 保存成功，"@nonexistentuser123" 可能被渲染为链接但指向不存在的用户（404）

### 无效格式 [负向]
步骤:
1. 进入 Description 编辑状态
2. 输入非法格式，例如 "@@username" 或 "@"
3. 保存描述

预期:
1. 进入编辑状态
2. 内容被输入
3. 保存成功，非法格式未被识别为 mention 链接，以纯文本显示

### 添加 @mention 用户提及 [正向]
步骤:
1. 执行 添加 @mention 用户提及 操作

预期:
1. 添加 @mention 用户提及 成功完成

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
- `docs/For_Users/card.md#Text editor`: "Add mention - type: to mention user use @(username), e.g. `@RARgames`"
- `docs/For_Users/card.md#Text editor`: "Alternatively you can paste links to link... user."
- `docs/For_Users/card.md#Text editor`: 功能点来源

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 添加 @mention 用户提及_正向 | for_users | 用户已登录并进入看板视图，卡片详情已打开，描述或评论处于编辑状态。 用户已登录，已进入看板并存在卡片 | 1. 打开卡片详情，进入 Description 或 Comments 编辑状态<br>2. 在文本编辑器中输入 "@RARgames"<br>3. 保存描述或评论<br>1. 进入 Description 编辑状态<br>2. 从剪贴板粘贴一个 GitHub 用户主页链接<br>3. 保存描述<br>1. 执行 添加 @mention 用户提及 操作<br>1. 通过菜单/快捷键等其他方式执行相同操作 | 1. 进入编辑状态<br>2. 内容被输入<br>3. 保存成功，"@RARgames" 被渲染为指向该用户资料的可点击链接<br>1. 进入编辑状态<br>2. 链接被粘贴<br>3. 保存成功，链接被正确渲染<br>1. 添加 @mention 用户提及 成功完成<br>1. 操作成功完成 | `docs/For_Users/card.md#Text editor`: "Add mention - type: to mention user use @(username), e.g. `@RARgames`"<br>`docs/For_Users/card.md#Text editor`: "Alternatively you can paste links to link... user."<br>`docs/For_Users/card.md#Text editor`: 功能点来源 |
| 添加 @mention 用户提及_反向 | for_users | 用户已登录并进入看板视图，卡片详情已打开，描述或评论处于编辑状态。 用户已登录，已进入看板并存在卡片 | 1. 进入 Description 编辑状态<br>2. 输入 "@nonexistentuser123"<br>3. 保存描述<br>1. 进入 Description 编辑状态<br>2. 输入非法格式，例如 "@@username" 或 "@"<br>3. 保存描述<br>1. 输入无效数据<br>2. 提交<br>1. 断开网络<br>2. 执行操作<br>1. 未登录状态下直接访问功能入口 | 1. 进入编辑状态<br>2. 内容被输入<br>3. 保存成功，"@nonexistentuser123" 可能被渲染为链接但指向不存在的用户（404）<br>1. 进入编辑状态<br>2. 内容被输入<br>3. 保存成功，非法格式未被识别为 mention 链接，以纯文本显示<br>1. 提示输入无效<br>1. 提示网络异常<br>2. 操作未生效<br>1. 重定向到登录页 | `docs/For_Users/card.md#Text editor`: "Add mention - type: to mention user use @(username), e.g. `@RARgames`"<br>`docs/For_Users/card.md#Text editor`: "Alternatively you can paste links to link... user."<br>`docs/For_Users/card.md#Text editor`: 功能点来源 |
