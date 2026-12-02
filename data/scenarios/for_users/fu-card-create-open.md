# 创建卡片并立即打开详情
by: case_designer, case_prospector
功能点编码: fu-card-create-open

## 关联功能
- 编码: fu-card-create-open
- 模块: For Users
- 依赖前置功能点: fc-board-view, fu-list-create

## 前置条件
用户已登录并进入看板视图，目标列表已存在，正在创建新卡片。
用户已登录，已进入看板并存在卡片

## 用例列表

### 创建卡片并立即打开详情 [正向]
步骤:
1. 在看板视图中，点击列表底部 "+ Add Card" 或从列表菜单选择 "Add Card"
2. 在输入框中输入卡片标题
3. 按 Ctrl + Enter 组合键

预期:
1. 输入框出现
2. 标题被输入
3. 新卡片被创建在列表底部，同时卡片详情视图立即在屏幕右侧打开

### 创建后正常打开详情与直接创建的区别 [替代]
步骤:
1. 输入卡片标题
2. 按 Enter 正常创建卡片
3. 再创建一张卡片，按 Ctrl + Enter
4. 对比两种方式的差异

预期:
1. 卡片创建，列表视图保持不变
2. 卡片创建，同时详情视图自动打开
3. 两种方式卡片都成功创建，但第二种方式省去了手动点击打开详情的步骤

### 空标题时按 Ctrl+Enter [边界]
步骤:
1. 点击 "+ Add Card"
2. 不输入内容，直接按 Ctrl + Enter

预期:
1. 输入框出现
2. 系统提示标题不能为空，或操作无响应，卡片未被创建

### 超长标题时按 Ctrl+Enter [边界]
步骤:
1. 点击 "+ Add Card"
2. 输入超长标题
3. 按 Ctrl + Enter

预期:
1. 输入框出现
2. 内容被输入
3. 系统提示标题过长，或卡片创建失败

### 无权限创建卡片 [负向]
步骤:
1. 以 Viewer 权限用户登录
2. 尝试创建卡片

预期:
1. 登录成功
2. 看板视图中不显示创建卡片入口，或操作被阻止并提示无权限

### 创建卡片并立即打开详情 [正向] （来自 case_prospector）
步骤:
1. 执行 创建卡片并立即打开详情 操作

预期:
1. 创建卡片并立即打开详情 成功完成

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
- `docs/For_Users/card.md#Creating, moving and deleting cards`: "After you write the title of the card, press `Enter` or 'Add card' button to create it; alternatively, you can press `Ctrl` + `Enter` combination to create the card and immidiately open it."
- `docs/For_Users/card.md#Creating, moving and deleting cards`: 功能点来源

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 创建卡片并立即打开详情_正向 | for_users | 用户已登录并进入看板视图，目标列表已存在，正在创建新卡片。 用户已登录，已进入看板并存在卡片 | 1. 在看板视图中，点击列表底部 "+ Add Card" 或从列表菜单选择 "Add Card"<br>2. 在输入框中输入卡片标题<br>3. 按 Ctrl + Enter 组合键<br>1. 输入卡片标题<br>2. 按 Enter 正常创建卡片<br>3. 再创建一张卡片，按 Ctrl + Enter<br>4. 对比两种方式的差异<br>1. 执行 创建卡片并立即打开详情 操作<br>1. 使用快捷键或快捷入口创建 | 1. 输入框出现<br>2. 标题被输入<br>3. 新卡片被创建在列表底部，同时卡片详情视图立即在屏幕右侧打开<br>1. 卡片创建，列表视图保持不变<br>2. 卡片创建，同时详情视图自动打开<br>3. 两种方式卡片都成功创建，但第二种方式省去了手动点击打开详情的步骤<br>1. 创建卡片并立即打开详情 成功完成<br>1. 创建成功 | `docs/For_Users/card.md#Creating, moving and deleting cards`: "After you write the title of the card, press `Enter` or 'Add card' button to create it; alternatively, you can press `Ctrl` + `Enter` combination to create the card and immidiately open it."<br>`docs/For_Users/card.md#Creating, moving and deleting cards`: 功能点来源 |
| 创建卡片并立即打开详情_反向 | for_users | 用户已登录并进入看板视图，目标列表已存在，正在创建新卡片。 用户已登录，已进入看板并存在卡片 | 1. 点击 "+ Add Card"<br>2. 不输入内容，直接按 Ctrl + Enter<br>1. 点击 "+ Add Card"<br>2. 输入超长标题<br>3. 按 Ctrl + Enter<br>1. 以 Viewer 权限用户登录<br>2. 尝试创建卡片<br>1. 创建与现有项同名的新项<br>1. 留空必填字段<br>2. 点击保存 | 1. 输入框出现<br>2. 系统提示标题不能为空，或操作无响应，卡片未被创建<br>1. 输入框出现<br>2. 内容被输入<br>3. 系统提示标题过长，或卡片创建失败<br>1. 登录成功<br>2. 看板视图中不显示创建卡片入口，或操作被阻止并提示无权限<br>1. 系统允许或提示已存在<br>1. 提示必填项不能为空 | `docs/For_Users/card.md#Creating, moving and deleting cards`: "After you write the title of the card, press `Enter` or 'Add card' button to create it; alternatively, you can press `Ctrl` + `Enter` combination to create the card and immidiately open it."<br>`docs/For_Users/card.md#Creating, moving and deleting cards`: 功能点来源 |
