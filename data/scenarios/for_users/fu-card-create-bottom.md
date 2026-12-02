# 在列表底部添加卡片
by: case_designer, case_prospector
功能点编码: fu-card-create-bottom

## 关联功能
- 编码: fu-card-create-bottom
- 模块: For Users
- 依赖前置功能点: fc-board-view, fu-list-create

## 前置条件
用户已登录并进入看板视图，目标列表已存在。
用户已登录，已进入看板并存在卡片

## 用例列表

### 在列表底部添加卡片并输入标题 [正向]
步骤:
1. 在看板视图中，找到目标列表
2. 点击列表底部的 "+ Add Card" 按钮
3. 在输入框中输入卡片标题
4. 按 Enter 键或点击 "Add card" 按钮

预期:
1. 看板视图正常显示
2. 输入框出现，光标定位在输入框中
3. 标题被输入
4. 新卡片被创建并显示在列表底部，输入框关闭

### 在列表底部添加卡片后取消 [替代]
步骤:
1. 点击列表底部的 "+ Add Card" 按钮
2. 输入部分标题内容
3. 点击 "Cancel" 按钮或点击看板空白处（未输入内容时）

预期:
1. 输入框出现
2. 内容被输入
3. 输入框关闭，卡片未被创建

### 标题为空时按 Enter [边界]
步骤:
1. 点击列表底部的 "+ Add Card" 按钮
2. 不输入任何内容，直接按 Enter

预期:
1. 输入框出现
2. 系统提示标题不能为空，或操作无响应，卡片未被创建

### 标题包含特殊字符 [边界]
步骤:
1. 点击列表底部的 "+ Add Card" 按钮
2. 输入包含特殊字符和 emoji 的标题，例如 "Test #1 🚀"
3. 按 Enter 确认

预期:
1. 输入框出现
2. 内容被输入
3. 卡片被创建，标题正确显示特殊字符和 emoji

### 无权限创建卡片 [负向]
步骤:
1. 以 Viewer 权限的用户登录
2. 进入看板视图
3. 查看列表底部

预期:
1. 登录成功
2. 看板视图正常显示
3. 列表底部不显示 "+ Add Card" 按钮，或按钮不可点击

### 在列表底部添加卡片 [正向]
步骤:
1. 点击列表底部 Add Card，输入标题后确认

预期:
1. 在列表底部添加卡片 成功完成

### 快捷创建 [替代]
步骤:
1. 使用快捷键或快捷入口创建

预期:
1. 创建成功

### 重复创建同名 [边界]
步骤:
1. 创建与现有项同名的新项

预期:
1. 系统允许或提示已存在

### 必填项缺失 [负向]
步骤:
1. 留空必填字段
2. 点击保存

预期:
1. 提示必填项不能为空

## 来源依据
- `docs/For_Users/card.md#Creating, moving and deleting cards`: "Click on the `+ Add Card` button at the bottom of an existing list."
- `docs/For_Users/card.md#Creating, moving and deleting cards`: "After you write the title of the card, press `Enter` or 'Add card' button to create it; alternatively, you can press `Ctrl` + `Enter` combination to create the card and immidiately open it. To abort creating a new card, press `Cancel` or click in an empty spot on the board"
- `docs/For_Users/card.md#Creating, moving and deleting cards`: 功能点来源

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 在列表底部添加卡片_正向 | for_users | 用户已登录并进入看板视图，目标列表已存在。 用户已登录，已进入看板并存在卡片 | 1. 在看板视图中，找到目标列表<br>2. 点击列表底部的 "+ Add Card" 按钮<br>3. 在输入框中输入卡片标题<br>4. 按 Enter 键或点击 "Add card" 按钮<br>1. 点击列表底部的 "+ Add Card" 按钮<br>2. 输入部分标题内容<br>3. 点击 "Cancel" 按钮或点击看板空白处（未输入内容时）<br>1. 点击列表底部 Add Card，输入标题后确认<br>1. 使用快捷键或快捷入口创建 | 1. 看板视图正常显示<br>2. 输入框出现，光标定位在输入框中<br>3. 标题被输入<br>4. 新卡片被创建并显示在列表底部，输入框关闭<br>1. 输入框出现<br>2. 内容被输入<br>3. 输入框关闭，卡片未被创建<br>1. 在列表底部添加卡片 成功完成<br>1. 创建成功 | `docs/For_Users/card.md#Creating, moving and deleting cards`: "Click on the `+ Add Card` button at the bottom of an existing list."<br>`docs/For_Users/card.md#Creating, moving and deleting cards`: "After you write the title of the card, press `Enter` or 'Add card' button to create it; alternatively, you can press `Ctrl` + `Enter` combination to create the card and immidiately open it. To abort creating a new card, press `Cancel` or click in an empty spot on the board"<br>`docs/For_Users/card.md#Creating, moving and deleting cards`: 功能点来源 |
| 在列表底部添加卡片_反向 | for_users | 用户已登录并进入看板视图，目标列表已存在。 用户已登录，已进入看板并存在卡片 | 1. 点击列表底部的 "+ Add Card" 按钮<br>2. 不输入任何内容，直接按 Enter<br>1. 点击列表底部的 "+ Add Card" 按钮<br>2. 输入包含特殊字符和 emoji 的标题，例如 "Test #1 🚀"<br>3. 按 Enter 确认<br>1. 以 Viewer 权限的用户登录<br>2. 进入看板视图<br>3. 查看列表底部<br>1. 创建与现有项同名的新项<br>1. 留空必填字段<br>2. 点击保存 | 1. 输入框出现<br>2. 系统提示标题不能为空，或操作无响应，卡片未被创建<br>1. 输入框出现<br>2. 内容被输入<br>3. 卡片被创建，标题正确显示特殊字符和 emoji<br>1. 登录成功<br>2. 看板视图正常显示<br>3. 列表底部不显示 "+ Add Card" 按钮，或按钮不可点击<br>1. 系统允许或提示已存在<br>1. 提示必填项不能为空 | `docs/For_Users/card.md#Creating, moving and deleting cards`: "Click on the `+ Add Card` button at the bottom of an existing list."<br>`docs/For_Users/card.md#Creating, moving and deleting cards`: "After you write the title of the card, press `Enter` or 'Add card' button to create it; alternatively, you can press `Ctrl` + `Enter` combination to create the card and immidiately open it. To abort creating a new card, press `Cancel` or click in an empty spot on the board"<br>`docs/For_Users/card.md#Creating, moving and deleting cards`: 功能点来源 |
