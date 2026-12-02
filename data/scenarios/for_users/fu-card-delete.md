# 删除卡片
by: case_designer, case_prospector
功能点编码: fu-card-delete

## 关联功能
- 编码: fu-card-delete
- 模块: For Users
- 依赖前置功能点: fc-board-view, fu-list-create

## 前置条件
用户已登录并进入看板视图，目标卡片已存在。
用户已登录，已进入看板并存在卡片

## 用例列表

### 从卡片菜单删除卡片 [正向]
步骤:
1. 在看板视图中，将鼠标悬停在目标卡片上
2. 点击卡片右上角出现的 ellipsis（三点）图标
3. 在弹出的卡片菜单中选择 "Delete Card"
4. 在确认弹窗中点击确认

预期:
1. 卡片右上角出现操作图标
2. 卡片菜单弹出
3. 确认删除弹窗出现
4. 弹窗关闭，卡片从看板中移除

### 从卡片详情删除卡片 [替代]
步骤:
1. 点击卡片打开卡片详情视图
2. 点击详情右上角显示的 bin（删除）图标
3. 在确认弹窗中点击确认

预期:
1. 卡片详情视图打开
2. 确认弹窗出现
3. 弹窗关闭，卡片详情关闭，卡片从看板中移除

### 取消删除 [边界]
步骤:
1. 悬停卡片，点击 ellipsis 图标
2. 选择 "Delete Card"
3. 在确认弹窗中点击取消或关闭弹窗

预期:
1. 菜单弹出
2. 确认弹窗出现
3. 弹窗关闭，卡片仍保留在看板中

### 删除包含大量数据的卡片 [边界]
步骤:
1. 打开一个包含附件、评论、标签、成员的卡片
2. 从卡片菜单选择删除
3. 确认删除

预期:
1. 卡片详情显示完整数据
2. 确认弹窗出现
3. 卡片被删除，所有关联数据（附件、评论等）一并被清除

### 无权限删除卡片 [负向]
步骤:
1. 以 Viewer 权限用户登录
2. 悬停卡片，查看操作选项

预期:
1. 登录成功
2. 卡片上不显示 ellipsis 图标，或菜单中无删除选项，或点击后提示无权限

### 删除卡片 [正向]
步骤:
1. 执行 删除卡片 操作

预期:
1. 删除卡片 成功完成

### 取消删除 [替代]
步骤:
1. 点击删除按钮
2. 在确认弹窗中点击取消

预期:
1. 卡片未被删除
2. 页面保持原样

### 无权限删除 [负向]
步骤:
1. 以只读用户身份查看卡片
2. 尝试点击删除

预期:
1. 无删除按钮或按钮不可用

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
- `docs/For_Users/card.md#Creating, moving and deleting cards`: "To delete the card, you have to move your mouse above the card you want to delete. After that, a three dot icon will appear. Click on it to open a card menu and select `Delete Card`."
- `docs/For_Users/card.md#Card options`: "Card view icons on the top-right corner: click the `bin` icon to delete card (it will open pop-up to confirm deleting)"
- `docs/For_Users/card.md#Creating, moving and deleting cards`: 功能点来源

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 删除卡片_正向 | for_users | 用户已登录并进入看板视图，目标卡片已存在。 用户已登录，已进入看板并存在卡片 | 1. 在看板视图中，将鼠标悬停在目标卡片上<br>2. 点击卡片右上角出现的 ellipsis（三点）图标<br>3. 在弹出的卡片菜单中选择 "Delete Card"<br>4. 在确认弹窗中点击确认<br>1. 点击卡片打开卡片详情视图<br>2. 点击详情右上角显示的 bin（删除）图标<br>3. 在确认弹窗中点击确认<br>1. 执行 删除卡片 操作<br>1. 点击删除按钮<br>2. 在确认弹窗中点击取消 | 1. 卡片右上角出现操作图标<br>2. 卡片菜单弹出<br>3. 确认删除弹窗出现<br>4. 弹窗关闭，卡片从看板中移除<br>1. 卡片详情视图打开<br>2. 确认弹窗出现<br>3. 弹窗关闭，卡片详情关闭，卡片从看板中移除<br>1. 删除卡片 成功完成<br>1. 卡片未被删除<br>2. 页面保持原样 | `docs/For_Users/card.md#Creating, moving and deleting cards`: "To delete the card, you have to move your mouse above the card you want to delete. After that, a three dot icon will appear. Click on it to open a card menu and select `Delete Card`."<br>`docs/For_Users/card.md#Card options`: "Card view icons on the top-right corner: click the `bin` icon to delete card (it will open pop-up to confirm deleting)"<br>`docs/For_Users/card.md#Creating, moving and deleting cards`: 功能点来源 |
| 删除卡片_反向 | for_users | 用户已登录并进入看板视图，目标卡片已存在。 用户已登录，已进入看板并存在卡片 | 1. 悬停卡片，点击 ellipsis 图标<br>2. 选择 "Delete Card"<br>3. 在确认弹窗中点击取消或关闭弹窗<br>1. 打开一个包含附件、评论、标签、成员的卡片<br>2. 从卡片菜单选择删除<br>3. 确认删除<br>1. 以 Viewer 权限用户登录<br>2. 悬停卡片，查看操作选项<br>1. 以只读用户身份查看卡片<br>2. 尝试点击删除<br>1. 断开网络<br>2. 执行操作<br>1. 未登录状态下直接访问功能入口 | 1. 菜单弹出<br>2. 确认弹窗出现<br>3. 弹窗关闭，卡片仍保留在看板中<br>1. 卡片详情显示完整数据<br>2. 确认弹窗出现<br>3. 卡片被删除，所有关联数据（附件、评论等）一并被清除<br>1. 登录成功<br>2. 卡片上不显示 ellipsis 图标，或菜单中无删除选项，或点击后提示无权限<br>1. 无删除按钮或按钮不可用<br>1. 提示网络异常<br>2. 操作未生效<br>1. 重定向到登录页 | `docs/For_Users/card.md#Creating, moving and deleting cards`: "To delete the card, you have to move your mouse above the card you want to delete. After that, a three dot icon will appear. Click on it to open a card menu and select `Delete Card`."<br>`docs/For_Users/card.md#Card options`: "Card view icons on the top-right corner: click the `bin` icon to delete card (it will open pop-up to confirm deleting)"<br>`docs/For_Users/card.md#Creating, moving and deleting cards`: 功能点来源 |
