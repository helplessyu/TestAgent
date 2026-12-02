# 通过卡片菜单移动卡片
by: case_designer, case_prospector
功能点编码: fu-card-move-menu

## 关联功能
- 编码: fu-card-move-menu
- 模块: For Users
- 依赖前置功能点: fc-board-view, fu-list-create, fc-card-open-detail

## 前置条件
用户已登录并进入看板视图，目标卡片已存在。
用户已登录，已进入看板并存在卡片

## 用例列表

### 通过卡片菜单移动到同看板其他列表 [正向]
步骤:
1. 在看板视图中，悬停目标卡片并点击 ellipsis 图标
2. 在卡片菜单中选择 "Move card to another project/board/list"
3. 保持当前项目和看板不变
4. 在下拉列表中选择目标列表
5. 确认移动

预期:
1. 卡片菜单弹出
2. 移动对话框打开
3. 当前项目/看板保持选中
4. 目标列表被选中
5. 对话框关闭，卡片移动到目标列表的顶部

### 从卡片详情移动卡片 [替代]
步骤:
1. 打开卡片详情视图
2. 在标题下方查看当前列表名称
3. 点击列表名称打开下拉选择器
4. 选择另一个列表
5. 确认移动

预期:
1. 卡片详情打开
2. 显示当前列表
3. 下拉列表出现
4. 新列表被选中
5. 卡片移动到所选列表顶部

### 移动到最后一个列表 [边界]
步骤:
1. 打开移动对话框
2. 选择看板中的最后一个列表
3. 确认移动

预期:
1. 移动对话框打开
2. 最后一个列表被选中
3. 卡片移动到该列表顶部

### 无权限移动 [负向]
步骤:
1. 以 Viewer 权限用户登录
2. 悬停卡片，打开卡片菜单
3. 查看移动选项

预期:
1. 登录成功
2. 菜单弹出
3. 菜单中不显示移动选项，或点击后提示无权限

### 通过卡片菜单移动卡片 [正向]
步骤:
1. 执行 通过卡片菜单移动卡片 操作

预期:
1. 通过卡片菜单移动卡片 成功完成

### 拖拽移动 [替代]
步骤:
1. 拖拽卡片到目标位置

预期:
1. 卡片移动到新位置

### 移动到无效位置 [负向]
步骤:
1. 尝试将卡片移动到不存在的列表

预期:
1. 操作失败或无任何变化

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
- `docs/For_Users/card.md#Card menu`: "Move card to another project/board/list"
- `docs/For_Users/card.md#Card options`: "List selection: Below the title of the card, it shows in which list the card is situated. Clicking on it will open dropdown list. Here you can select in which list the card should be moved (it will appear at the top of the list)."
- `docs/For_Users/card.md#Card menu`: 功能点来源

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 通过卡片菜单移动卡片_正向 | for_users | 用户已登录并进入看板视图，目标卡片已存在。 用户已登录，已进入看板并存在卡片 | 1. 在看板视图中，悬停目标卡片并点击 ellipsis 图标<br>2. 在卡片菜单中选择 "Move card to another project/board/list"<br>3. 保持当前项目和看板不变<br>4. 在下拉列表中选择目标列表<br>5. 确认移动<br>1. 打开卡片详情视图<br>2. 在标题下方查看当前列表名称<br>3. 点击列表名称打开下拉选择器<br>4. 选择另一个列表<br>5. 确认移动<br>1. 执行 通过卡片菜单移动卡片 操作<br>1. 拖拽卡片到目标位置 | 1. 卡片菜单弹出<br>2. 移动对话框打开<br>3. 当前项目/看板保持选中<br>4. 目标列表被选中<br>5. 对话框关闭，卡片移动到目标列表的顶部<br>1. 卡片详情打开<br>2. 显示当前列表<br>3. 下拉列表出现<br>4. 新列表被选中<br>5. 卡片移动到所选列表顶部<br>1. 通过卡片菜单移动卡片 成功完成<br>1. 卡片移动到新位置 | `docs/For_Users/card.md#Card menu`: "Move card to another project/board/list"<br>`docs/For_Users/card.md#Card options`: "List selection: Below the title of the card, it shows in which list the card is situated. Clicking on it will open dropdown list. Here you can select in which list the card should be moved (it will appear at the top of the list)."<br>`docs/For_Users/card.md#Card menu`: 功能点来源 |
| 通过卡片菜单移动卡片_反向 | for_users | 用户已登录并进入看板视图，目标卡片已存在。 用户已登录，已进入看板并存在卡片 | 1. 打开移动对话框<br>2. 选择看板中的最后一个列表<br>3. 确认移动<br>1. 以 Viewer 权限用户登录<br>2. 悬停卡片，打开卡片菜单<br>3. 查看移动选项<br>1. 尝试将卡片移动到不存在的列表<br>1. 断开网络<br>2. 执行操作<br>1. 未登录状态下直接访问功能入口 | 1. 移动对话框打开<br>2. 最后一个列表被选中<br>3. 卡片移动到该列表顶部<br>1. 登录成功<br>2. 菜单弹出<br>3. 菜单中不显示移动选项，或点击后提示无权限<br>1. 操作失败或无任何变化<br>1. 提示网络异常<br>2. 操作未生效<br>1. 重定向到登录页 | `docs/For_Users/card.md#Card menu`: "Move card to another project/board/list"<br>`docs/For_Users/card.md#Card options`: "List selection: Below the title of the card, it shows in which list the card is situated. Clicking on it will open dropdown list. Here you can select in which list the card should be moved (it will appear at the top of the list)."<br>`docs/For_Users/card.md#Card menu`: 功能点来源 |
