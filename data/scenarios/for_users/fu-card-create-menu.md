# 从列表菜单添加卡片
by: case_designer, case_prospector
功能点编码: fu-card-create-menu

## 关联功能
- 编码: fu-card-create-menu
- 模块: For Users
- 依赖前置功能点: fc-board-view, fu-list-create

## 前置条件
用户已登录并进入看板视图，目标列表已存在。
用户已登录，已进入看板并存在卡片

## 用例列表

### 从列表菜单添加卡片 [正向]
步骤:
1. 在看板视图中，找到目标列表
2. 点击列表右上角的 ellipsis（三点）图标
3. 在下拉菜单中选择 "Add Card"
4. 在输入框中输入卡片标题
5. 按 Enter 或点击 "Add card" 按钮

预期:
1. 看板视图正常显示
2. 列表菜单弹出
3. 输入框出现在列表底部
4. 标题被输入
5. 新卡片被创建并显示在列表底部

### 从列表菜单添加后取消 [替代]
步骤:
1. 点击列表右上角 ellipsis 图标
2. 选择 "Add Card"
3. 输入部分标题
4. 点击 "Cancel"

预期:
1. 菜单弹出
2. 输入框出现
3. 内容被输入
4. 输入框关闭，卡片未被创建

### 空标题确认 [边界]
步骤:
1. 从列表菜单选择 "Add Card"
2. 不输入内容直接按 Enter

预期:
1. 输入框出现
2. 系统提示标题不能为空，或操作无响应

### 超长标题 [边界]
步骤:
1. 从列表菜单选择 "Add Card"
2. 输入超过系统限制长度的标题
3. 按 Enter 确认

预期:
1. 输入框出现
2. 内容被输入
3. 系统提示标题过长，或标题被截断保存

### 无权限添加卡片 [负向]
步骤:
1. 以 Viewer 权限用户登录
2. 进入看板视图
3. 查看列表右上角菜单

预期:
1. 登录成功
2. 看板视图显示
3. 列表右上角不显示 ellipsis 图标，或菜单中无 "Add Card" 选项

### 从列表菜单添加卡片 [正向] （来自 case_prospector）
步骤:
1. 执行 从列表菜单添加卡片 操作

预期:
1. 从列表菜单添加卡片 成功完成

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
- `docs/For_Users/card.md#Creating, moving and deleting cards`: "Click the `ellipsis` icon at the top-right of the list and select `Add Card`. It will create card at the bottom of the list."
- `docs/For_Users/card.md#Creating, moving and deleting cards`: 功能点来源

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 从列表菜单添加卡片_正向 | for_users | 用户已登录并进入看板视图，目标列表已存在。 用户已登录，已进入看板并存在卡片 | 1. 在看板视图中，找到目标列表<br>2. 点击列表右上角的 ellipsis（三点）图标<br>3. 在下拉菜单中选择 "Add Card"<br>4. 在输入框中输入卡片标题<br>5. 按 Enter 或点击 "Add card" 按钮<br>1. 点击列表右上角 ellipsis 图标<br>2. 选择 "Add Card"<br>3. 输入部分标题<br>4. 点击 "Cancel"<br>1. 执行 从列表菜单添加卡片 操作<br>1. 使用快捷键或快捷入口创建 | 1. 看板视图正常显示<br>2. 列表菜单弹出<br>3. 输入框出现在列表底部<br>4. 标题被输入<br>5. 新卡片被创建并显示在列表底部<br>1. 菜单弹出<br>2. 输入框出现<br>3. 内容被输入<br>4. 输入框关闭，卡片未被创建<br>1. 从列表菜单添加卡片 成功完成<br>1. 创建成功 | `docs/For_Users/card.md#Creating, moving and deleting cards`: "Click the `ellipsis` icon at the top-right of the list and select `Add Card`. It will create card at the bottom of the list."<br>`docs/For_Users/card.md#Creating, moving and deleting cards`: 功能点来源 |
| 从列表菜单添加卡片_反向 | for_users | 用户已登录并进入看板视图，目标列表已存在。 用户已登录，已进入看板并存在卡片 | 1. 从列表菜单选择 "Add Card"<br>2. 不输入内容直接按 Enter<br>1. 从列表菜单选择 "Add Card"<br>2. 输入超过系统限制长度的标题<br>3. 按 Enter 确认<br>1. 以 Viewer 权限用户登录<br>2. 进入看板视图<br>3. 查看列表右上角菜单<br>1. 创建与现有项同名的新项<br>1. 留空必填字段<br>2. 点击保存 | 1. 输入框出现<br>2. 系统提示标题不能为空，或操作无响应<br>1. 输入框出现<br>2. 内容被输入<br>3. 系统提示标题过长，或标题被截断保存<br>1. 登录成功<br>2. 看板视图显示<br>3. 列表右上角不显示 ellipsis 图标，或菜单中无 "Add Card" 选项<br>1. 系统允许或提示已存在<br>1. 提示必填项不能为空 | `docs/For_Users/card.md#Creating, moving and deleting cards`: "Click the `ellipsis` icon at the top-right of the list and select `Add Card`. It will create card at the bottom of the list."<br>`docs/For_Users/card.md#Creating, moving and deleting cards`: 功能点来源 |
