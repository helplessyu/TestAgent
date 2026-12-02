# 从列表菜单添加卡片
by: case_designer, case_prospector
功能点编码: fu-list-add-card-menu

## 关联功能
- 编码: fu-list-add-card-menu
- 模块: For Users
- 依赖前置功能点: fc-board-view, fu-board-create

## 前置条件
用户已登录，且在看板视图中
用户已登录，当前处于某看板视图，且看板中已存在至少一个列表。

## 用例列表

### 从列表右上角菜单添加卡片 [正向]
步骤:
1. 在看板中，将鼠标悬停在目标列表上。
2. 点击列表右上角的省略号（ellipsis）图标，打开列表菜单。
3. 选择 "Add Card"。
4. 输入卡片标题。
5. 按 Enter 或点击 Add card 按钮。

预期:
1. 新卡片出现在该列表的底部。
2. 卡片标题与输入内容一致。

### 从列表底部 Add Card 按钮添加 [替代]
步骤:
1. 在看板中，点击某列表底部的 "+ Add Card" 按钮。
2. 输入卡片标题并确认。

预期:
1. 新卡片出现在该列表底部。

### 添加卡片后取消输入 [边界]
步骤:
1. 打开添加卡片输入框，不输入任何内容。
2. 点击 Cancel 或看板空白处。

预期:
1. 卡片未创建，输入框关闭。

### 无权限时尝试添加卡片 [负向]
步骤:
1. 以无编辑权限的用户身份尝试在某列表中添加卡片。

预期:
1. Add Card 按钮或菜单项不可见，或点击后提示权限不足。

### 点击列表底部 Add Card 添加 [正向]
步骤:
1. 在看板视图中，找到某个列表底部的 "Add Card" 按钮
2. 点击按钮
3. 在出现的输入框中输入卡片名称
4. 按 Enter 或点击确认

预期:
1. 出现卡片名称输入框
2. 名称显示在输入框中
3. 新卡片出现在列表中

### 点击列表顶部菜单中的 Add Card [替代]
步骤:
1. 点击列表标题旁的 Edit List (ellipsis) 图标
2. 在菜单中选择 Add Card
3. 输入名称并确认

预期:
1. 列表菜单弹出
2. Add Card 选项可选
3. 新卡片成功添加到列表

### 添加空名称卡片 [负向]
步骤:
1. 点击 Add Card 按钮
2. 不输入任何内容直接按 Enter

预期:
1. 系统拒绝保存空名称卡片

## 来源依据
- `docs/For_Users/list.md#Creating, editing and deleting the list`: "By clicking on 'Add Card' you can create a new card at the bottom of the list."
- `docs/For_Users/card.md#Creating, moving and deleting cards`: "Click on the `+ Add Card` button at the bottom of an existing list. Click the `ellipsis` icon at the top-right of the list and select `Add Card`."
- `依据通用经验`: 空值取消、无权限访问。
- `docs/For_Users/list.md#Creating, editing and deleting the list`: "Click the Add Card button at the bottom of the list to add a new card"
- `依据实测观察`: 列表底部显示 "Add Card" 按钮，点击后出现卡片名称输入框

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 从列表菜单添加卡片_正向 | for_users | 用户已登录，且在看板视图中 用户已登录，当前处于某看板视图，且看板中已存在至少一个列表。 | 1. 在看板中，将鼠标悬停在目标列表上。<br>2. 点击列表右上角的省略号（ellipsis）图标，打开列表菜单。<br>3. 选择 "Add Card"。<br>4. 输入卡片标题。<br>5. 按 Enter 或点击 Add card 按钮。<br>1. 在看板中，点击某列表底部的 "+ Add Card" 按钮。<br>2. 输入卡片标题并确认。<br>1. 在看板视图中，找到某个列表底部的 "Add Card" 按钮<br>2. 点击按钮<br>3. 在出现的输入框中输入卡片名称<br>4. 按 Enter 或点击确认<br>1. 点击列表标题旁的 Edit List (ellipsis) 图标<br>2. 在菜单中选择 Add Card<br>3. 输入名称并确认 | 1. 新卡片出现在该列表的底部。<br>2. 卡片标题与输入内容一致。<br>1. 新卡片出现在该列表底部。<br>1. 出现卡片名称输入框<br>2. 名称显示在输入框中<br>3. 新卡片出现在列表中<br>1. 列表菜单弹出<br>2. Add Card 选项可选<br>3. 新卡片成功添加到列表 | `docs/For_Users/list.md#Creating, editing and deleting the list`: "By clicking on 'Add Card' you can create a new card at the bottom of the list."<br>`docs/For_Users/card.md#Creating, moving and deleting cards`: "Click on the `+ Add Card` button at the bottom of an existing list. Click the `ellipsis` icon at the top-right of the list and select `Add Card`."<br>`docs/For_Users/list.md#Creating, editing and deleting the list`: "Click the Add Card button at the bottom of the list to add a new card"<br>`依据通用经验`: 空值取消、无权限访问。 |
| 从列表菜单添加卡片_反向 | for_users | 用户已登录，且在看板视图中 用户已登录，当前处于某看板视图，且看板中已存在至少一个列表。 | 1. 打开添加卡片输入框，不输入任何内容。<br>2. 点击 Cancel 或看板空白处。<br>1. 以无编辑权限的用户身份尝试在某列表中添加卡片。<br>1. 点击 Add Card 按钮<br>2. 不输入任何内容直接按 Enter | 1. 卡片未创建，输入框关闭。<br>1. Add Card 按钮或菜单项不可见，或点击后提示权限不足。<br>1. 系统拒绝保存空名称卡片 | `docs/For_Users/list.md#Creating, editing and deleting the list`: "By clicking on 'Add Card' you can create a new card at the bottom of the list."<br>`docs/For_Users/card.md#Creating, moving and deleting cards`: "Click on the `+ Add Card` button at the bottom of an existing list. Click the `ellipsis` icon at the top-right of the list and select `Add Card`."<br>`docs/For_Users/list.md#Creating, editing and deleting the list`: "Click the Add Card button at the bottom of the list to add a new card"<br>`依据通用经验`: 空值取消、无权限访问。 |
