# 复制卡片
by: case_designer, case_prospector
功能点编码: fu-card-duplicate

## 关联功能
- 编码: fu-card-duplicate
- 模块: For Users
- 依赖前置功能点: fc-board-view, fu-list-create

## 前置条件
用户已登录并进入看板视图，目标卡片已存在。
用户已登录，已进入看板并存在卡片

## 用例列表

### 复制普通卡片 [正向]
步骤:
1. 在看板视图中，将鼠标悬停在目标卡片上
2. 点击卡片右上角出现的 ellipsis（三点）图标
3. 在弹出的卡片菜单中选择 "Duplicate card"

预期:
1. 卡片右上角出现操作图标
2. 卡片菜单弹出
3. 菜单关闭，原卡片正下方出现一张完全相同的新卡片

### 复制包含附件和标签的卡片 [边界]
步骤:
1. 打开包含附件、标签、成员的卡片
2. 从卡片菜单选择 "Duplicate card"

预期:
1. 卡片详情显示完整数据
2. 复制出的新卡片包含与原卡片相同的附件、标签、成员等信息

### 复制位于列表末尾的卡片 [边界]
步骤:
1. 找到列表中的最后一张卡片
2. 复制该卡片

预期:
1. 卡片被选中
2. 新卡片出现在列表末尾（原卡片下方，即列表最底部）

### 无权限复制卡片 [负向]
步骤:
1. 以 Viewer 权限用户登录
2. 悬停卡片，查看卡片菜单

预期:
1. 登录成功
2. 卡片菜单中不显示 "Duplicate card" 选项，或点击后提示无权限

### 复制卡片 [正向]
步骤:
1. 执行 复制卡片 操作

预期:
1. 复制卡片 成功完成

### 复制到剪贴板 [正向]
步骤:
1. 点击复制链接
2. 粘贴到地址栏

预期:
1. 链接成功复制
2. 粘贴后可直接访问

### 重复复制 [边界]
步骤:
1. 连续多次点击复制

预期:
1. 每次复制均成功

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
- `docs/For_Users/card.md#Card menu`: "Duplicate card, which will create exact same copy of the card directly below it in the list"
- `docs/For_Users/card.md#Card menu`: 功能点来源

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 复制卡片_正向 | for_users | 用户已登录并进入看板视图，目标卡片已存在。 用户已登录，已进入看板并存在卡片 | 1. 在看板视图中，将鼠标悬停在目标卡片上<br>2. 点击卡片右上角出现的 ellipsis（三点）图标<br>3. 在弹出的卡片菜单中选择 "Duplicate card"<br>1. 执行 复制卡片 操作<br>1. 点击复制链接<br>2. 粘贴到地址栏 | 1. 卡片右上角出现操作图标<br>2. 卡片菜单弹出<br>3. 菜单关闭，原卡片正下方出现一张完全相同的新卡片<br>1. 复制卡片 成功完成<br>1. 链接成功复制<br>2. 粘贴后可直接访问 | `docs/For_Users/card.md#Card menu`: "Duplicate card, which will create exact same copy of the card directly below it in the list"<br>`docs/For_Users/card.md#Card menu`: 功能点来源 |
| 复制卡片_反向 | for_users | 用户已登录并进入看板视图，目标卡片已存在。 用户已登录，已进入看板并存在卡片 | 1. 打开包含附件、标签、成员的卡片<br>2. 从卡片菜单选择 "Duplicate card"<br>1. 找到列表中的最后一张卡片<br>2. 复制该卡片<br>1. 以 Viewer 权限用户登录<br>2. 悬停卡片，查看卡片菜单<br>1. 连续多次点击复制<br>1. 断开网络<br>2. 执行操作<br>1. 未登录状态下直接访问功能入口 | 1. 卡片详情显示完整数据<br>2. 复制出的新卡片包含与原卡片相同的附件、标签、成员等信息<br>1. 卡片被选中<br>2. 新卡片出现在列表末尾（原卡片下方，即列表最底部）<br>1. 登录成功<br>2. 卡片菜单中不显示 "Duplicate card" 选项，或点击后提示无权限<br>1. 每次复制均成功<br>1. 提示网络异常<br>2. 操作未生效<br>1. 重定向到登录页 | `docs/For_Users/card.md#Card menu`: "Duplicate card, which will create exact same copy of the card directly below it in the list"<br>`docs/For_Users/card.md#Card menu`: 功能点来源 |
