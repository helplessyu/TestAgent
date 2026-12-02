# 拖放移动卡片到不同列表
by: case_designer, case_prospector
功能点编码: fu-card-move-dnd

## 关联功能
- 编码: fu-card-move-dnd
- 模块: For Users
- 依赖前置功能点: fc-board-view, fu-list-create, fc-card-open-detail

## 前置条件
用户已登录并进入看板视图，目标卡片已存在，看板中有至少两个列表。
用户已登录，已进入看板并存在卡片

## 用例列表

### 拖放卡片到同看板其他列表 [正向]
步骤:
1. 在看板视图中，找到目标卡片
2. 点击并按住卡片
3. 将卡片拖动到另一个列表的目标位置
4. 释放鼠标

预期:
1. 看板视图正常显示
2. 卡片被选中，跟随鼠标移动
3. 目标列表出现放置区域提示
4. 卡片被移动到目标列表的指定位置

### 拖放到隐藏列表 [替代]
步骤:
1. 点击并按住目标卡片
2. 将卡片拖动到一个已隐藏的列表区域
3. 释放鼠标

预期:
1. 卡片被选中
2. 隐藏列表标题被下推，提示放置目标
3. 卡片被放置在该隐藏列表的底部

### 拖放到列表边界 [边界]
步骤:
1. 点击并按住目标卡片
2. 将卡片拖动到列表的最顶部或最底部
3. 释放鼠标

预期:
1. 卡片被选中
2. 列表边界出现放置提示线
3. 卡片被放置到列表的顶部或底部

### 快速连续拖放多张卡片 [边界]
步骤:
1. 连续快速拖动多张卡片到不同列表

预期:
1. 每张卡片都被正确移动，无位置错乱或卡片丢失

### 无权限移动卡片 [负向]
步骤:
1. 以 Viewer 权限用户登录
2. 尝试拖动卡片

预期:
1. 登录成功
2. 卡片不可被拖动，或拖动后自动弹回原位，或提示无权限

### 拖放移动卡片到不同列表 [正向]
步骤:
1. 在卡片详情点击 Move Card To List 并选择目标列表

预期:
1. 拖放移动卡片到不同列表 成功完成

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
- `docs/For_Users/card.md#Creating, moving and deleting cards`: "The easiest way to move cards across the board is to drag and drop it in the desired place - just click and hold it! You can put card in both open and hidden lists. When dropping to the hidden list, it will be placed at the bottom of this list."
- `docs/For_Users/card.md#Creating, moving and deleting cards`: 功能点来源

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 拖放移动卡片到不同列表_正向 | for_users | 用户已登录并进入看板视图，目标卡片已存在，看板中有至少两个列表。 用户已登录，已进入看板并存在卡片 | 1. 在看板视图中，找到目标卡片<br>2. 点击并按住卡片<br>3. 将卡片拖动到另一个列表的目标位置<br>4. 释放鼠标<br>1. 点击并按住目标卡片<br>2. 将卡片拖动到一个已隐藏的列表区域<br>3. 释放鼠标<br>1. 在卡片详情点击 Move Card To List 并选择目标列表<br>1. 拖拽卡片到目标位置 | 1. 看板视图正常显示<br>2. 卡片被选中，跟随鼠标移动<br>3. 目标列表出现放置区域提示<br>4. 卡片被移动到目标列表的指定位置<br>1. 卡片被选中<br>2. 隐藏列表标题被下推，提示放置目标<br>3. 卡片被放置在该隐藏列表的底部<br>1. 拖放移动卡片到不同列表 成功完成<br>1. 卡片移动到新位置 | `docs/For_Users/card.md#Creating, moving and deleting cards`: "The easiest way to move cards across the board is to drag and drop it in the desired place - just click and hold it! You can put card in both open and hidden lists. When dropping to the hidden list, it will be placed at the bottom of this list."<br>`docs/For_Users/card.md#Creating, moving and deleting cards`: 功能点来源 |
| 拖放移动卡片到不同列表_反向 | for_users | 用户已登录并进入看板视图，目标卡片已存在，看板中有至少两个列表。 用户已登录，已进入看板并存在卡片 | 1. 点击并按住目标卡片<br>2. 将卡片拖动到列表的最顶部或最底部<br>3. 释放鼠标<br>1. 连续快速拖动多张卡片到不同列表<br>1. 以 Viewer 权限用户登录<br>2. 尝试拖动卡片<br>1. 尝试将卡片移动到不存在的列表<br>1. 断开网络<br>2. 执行操作<br>1. 未登录状态下直接访问功能入口 | 1. 卡片被选中<br>2. 列表边界出现放置提示线<br>3. 卡片被放置到列表的顶部或底部<br>1. 每张卡片都被正确移动，无位置错乱或卡片丢失<br>1. 登录成功<br>2. 卡片不可被拖动，或拖动后自动弹回原位，或提示无权限<br>1. 操作失败或无任何变化<br>1. 提示网络异常<br>2. 操作未生效<br>1. 重定向到登录页 | `docs/For_Users/card.md#Creating, moving and deleting cards`: "The easiest way to move cards across the board is to drag and drop it in the desired place - just click and hold it! You can put card in both open and hidden lists. When dropping to the hidden list, it will be placed at the bottom of this list."<br>`docs/For_Users/card.md#Creating, moving and deleting cards`: 功能点来源 |
