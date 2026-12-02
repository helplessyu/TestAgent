# 移动卡片到其他项目/看板
by: case_designer, case_prospector
功能点编码: fu-card-move-cross-project

## 关联功能
- 编码: fu-card-move-cross-project
- 模块: For Users
- 依赖前置功能点: fc-board-view, fu-list-create, fc-card-open-detail

## 前置条件
用户已登录并进入看板视图，目标卡片已存在，目标项目/看板/列表已存在。
用户已登录，已进入看板并存在卡片

## 用例列表

### 移动卡片到其他项目 [正向]
步骤:
1. 在看板视图中，悬停目标卡片并点击 ellipsis 图标
2. 在卡片菜单中选择 "Move card to another project/board/list"
3. 在弹出的移动对话框中，选择目标项目
4. 选择目标看板
5. 选择目标列表
6. 确认移动

预期:
1. 卡片菜单弹出
2. 移动对话框打开
3. 目标项目被选中
4. 目标看板下拉更新
5. 目标列表被选中
6. 对话框关闭，卡片从当前看板消失，出现在目标项目看板的指定列表中

### 移动卡片到同项目其他看板 [替代]
步骤:
1. 打开卡片菜单，选择移动选项
2. 保持当前项目不变
3. 选择同项目下的另一个看板
4. 选择目标列表并确认

预期:
1. 移动对话框打开
2. 当前项目保持选中
3. 新看板被选中
4. 卡片移动到同项目其他看板的指定列表

### 移动卡片到同看板其他列表 [替代]
步骤:
1. 打开卡片菜单，选择移动选项
2. 保持当前项目和看板不变
3. 选择当前看板下的另一个列表
4. 确认移动

预期:
1. 移动对话框打开
2. 当前项目和看板保持选中
3. 新列表被选中
4. 卡片移动到同看板的指定列表顶部

### 移动到无权限的项目 [边界]
步骤:
1. 打开卡片菜单，选择移动选项
2. 查看可选的项目列表

预期:
1. 移动对话框打开
2. 无权限的项目不在下拉列表中显示，或选择后提示无权限

### 目标项目不存在 [负向]
步骤:
1. 在移动对话框打开时，目标项目已被其他用户删除
2. 尝试确认移动

预期:
1. 移动对话框显示
2. 系统提示目标项目不存在或已删除，移动失败

### 移动卡片到其他项目/看板 [正向]
步骤:
1. 执行 移动卡片到其他项目/看板 操作

预期:
1. 移动卡片到其他项目/看板 成功完成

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
- `docs/For_Users/card.md#Card menu`: "Move card to another project/board/list (note that this is the only way to move the card to another project or board, as drag & dropping the card works only on the lists in a current board)"
- `docs/For_Users/card.md#Card menu`: 功能点来源

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 移动卡片到其他项目/看板_正向 | for_users | 用户已登录并进入看板视图，目标卡片已存在，目标项目/看板/列表已存在。 用户已登录，已进入看板并存在卡片 | 1. 在看板视图中，悬停目标卡片并点击 ellipsis 图标<br>2. 在卡片菜单中选择 "Move card to another project/board/list"<br>3. 在弹出的移动对话框中，选择目标项目<br>4. 选择目标看板<br>5. 选择目标列表<br>6. 确认移动<br>1. 打开卡片菜单，选择移动选项<br>2. 保持当前项目不变<br>3. 选择同项目下的另一个看板<br>4. 选择目标列表并确认<br>1. 打开卡片菜单，选择移动选项<br>2. 保持当前项目和看板不变<br>3. 选择当前看板下的另一个列表<br>4. 确认移动<br>1. 执行 移动卡片到其他项目/看板 操作<br>1. 拖拽卡片到目标位置 | 1. 卡片菜单弹出<br>2. 移动对话框打开<br>3. 目标项目被选中<br>4. 目标看板下拉更新<br>5. 目标列表被选中<br>6. 对话框关闭，卡片从当前看板消失，出现在目标项目看板的指定列表中<br>1. 移动对话框打开<br>2. 当前项目保持选中<br>3. 新看板被选中<br>4. 卡片移动到同项目其他看板的指定列表<br>1. 移动对话框打开<br>2. 当前项目和看板保持选中<br>3. 新列表被选中<br>4. 卡片移动到同看板的指定列表顶部<br>1. 移动卡片到其他项目/看板 成功完成<br>1. 卡片移动到新位置 | `docs/For_Users/card.md#Card menu`: "Move card to another project/board/list (note that this is the only way to move the card to another project or board, as drag & dropping the card works only on the lists in a current board)"<br>`docs/For_Users/card.md#Card menu`: 功能点来源 |
| 移动卡片到其他项目/看板_反向 | for_users | 用户已登录并进入看板视图，目标卡片已存在，目标项目/看板/列表已存在。 用户已登录，已进入看板并存在卡片 | 1. 打开卡片菜单，选择移动选项<br>2. 查看可选的项目列表<br>1. 在移动对话框打开时，目标项目已被其他用户删除<br>2. 尝试确认移动<br>1. 尝试将卡片移动到不存在的列表<br>1. 断开网络<br>2. 执行操作<br>1. 未登录状态下直接访问功能入口 | 1. 移动对话框打开<br>2. 无权限的项目不在下拉列表中显示，或选择后提示无权限<br>1. 移动对话框显示<br>2. 系统提示目标项目不存在或已删除，移动失败<br>1. 操作失败或无任何变化<br>1. 提示网络异常<br>2. 操作未生效<br>1. 重定向到登录页 | `docs/For_Users/card.md#Card menu`: "Move card to another project/board/list (note that this is the only way to move the card to another project or board, as drag & dropping the card works only on the lists in a current board)"<br>`docs/For_Users/card.md#Card menu`: 功能点来源 |
