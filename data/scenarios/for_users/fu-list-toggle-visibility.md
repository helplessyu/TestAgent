# 隐藏/展开列表
by: case_designer, case_prospector
功能点编码: fu-list-toggle-visibility

## 关联功能
- 编码: fu-list-toggle-visibility
- 模块: For Users
- 依赖前置功能点: fc-board-view, fu-board-create, fu-list-create

## 前置条件
用户已登录，在看板视图中
用户已登录，当前处于某看板视图，看板中存在至少一个列表。

## 用例列表

### 隐藏列表 [正向]
步骤:
1. 在看板中，点击目标列表名称左侧的三角形按钮（向右指向）。

预期:
1. 列表内的卡片被折叠隐藏，列表宽度缩窄。
2. 列表上显示该列表所含卡片数量。
3. 三角形图标方向变为向下（或对应折叠状态）。

### 展开列表 [正向]
步骤:
1. 对已隐藏的列表，再次点击其左侧的三角形按钮。

预期:
1. 列表恢复原始宽度，内部卡片重新展开显示。
2. 三角形图标方向恢复。

### 隐藏含卡片的列表 [边界]
步骤:
1. 选择一张包含多张卡片的列表进行隐藏。

预期:
1. 列表折叠后，卡片数量正确显示在折叠后的列表标题旁。

### 隐藏空列表 [边界]
步骤:
1. 选择一个不含任何卡片的列表进行隐藏。

预期:
1. 列表正常折叠，卡片数量显示为 0 或不显示数量。

### 无权限用户尝试隐藏/展开 [负向]
步骤:
1. 以仅查看权限的用户身份尝试点击三角形按钮。

预期:
1. 按钮隐藏或不可点击，或仅影响当前用户本地视图（若仅本地状态）。

### 点击 Collapse List 隐藏列表 [正向]
步骤:
1. 在看板视图中，点击列表标题左侧的 "Collapse List" 按钮（向下/向左箭头图标）
2. 观察列表状态

预期:
1. 列表内容区域折叠隐藏，仅保留列表标题栏
2. 按钮图标变为 "Expand List"（向右/向下箭头）
3. 标题旁显示 "N cards" 计数

### 点击 Expand List 展开列表 [替代]
步骤:
1. 在已折叠列表的标题栏上，点击 "Expand List" 按钮

预期:
1. 列表内容区域展开，显示所有卡片
2. 按钮图标恢复为 "Collapse List"

### 隐藏所有列表 [边界]
步骤:
1. 逐个点击所有列表的 Collapse List 按钮

预期:
1. 所有列表仅显示标题栏，看板视图横向收缩

## 来源依据
- `docs/For_Users/list.md#List navigation`: "You can hide/unhide all lists (empty or with cards) by clicking on the little triangle button in the top-left corner of the list (right next to its name). This feature is very handy for decluttering your board view and/or hiding unnecesarry lists. Hidden list will have the number of holded cards displayed on them (see screenshot)."
- `依据通用经验`: 空列表边界、无权限保护。
- `docs/For_Users/list.md#List navigation`: "Click the Collapse/Expand List button to hide or show list contents"
- `依据实测观察`: 每个列表标题栏有 Collapse List 按钮，折叠后显示 "Expand List" 按钮和卡片计数

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 隐藏/展开列表_正向 | for_users | 用户已登录，在看板视图中 用户已登录，当前处于某看板视图，看板中存在至少一个列表。 | 1. 在看板中，点击目标列表名称左侧的三角形按钮（向右指向）。<br>1. 对已隐藏的列表，再次点击其左侧的三角形按钮。<br>1. 在看板视图中，点击列表标题左侧的 "Collapse List" 按钮（向下/向左箭头图标）<br>2. 观察列表状态<br>1. 在已折叠列表的标题栏上，点击 "Expand List" 按钮 | 1. 列表内的卡片被折叠隐藏，列表宽度缩窄。<br>2. 列表上显示该列表所含卡片数量。<br>3. 三角形图标方向变为向下（或对应折叠状态）。<br>1. 列表恢复原始宽度，内部卡片重新展开显示。<br>2. 三角形图标方向恢复。<br>1. 列表内容区域折叠隐藏，仅保留列表标题栏<br>2. 按钮图标变为 "Expand List"（向右/向下箭头）<br>3. 标题旁显示 "N cards" 计数<br>1. 列表内容区域展开，显示所有卡片<br>2. 按钮图标恢复为 "Collapse List" | `docs/For_Users/list.md#List navigation`: "You can hide/unhide all lists (empty or with cards) by clicking on the little triangle button in the top-left corner of the list (right next to its name). This feature is very handy for decluttering your board view and/or hiding unnecesarry lists. Hidden list will have the number of holded cards displayed on them (see screenshot)."<br>`docs/For_Users/list.md#List navigation`: "Click the Collapse/Expand List button to hide or show list contents"<br>`依据通用经验`: 空列表边界、无权限保护。 |
| 隐藏/展开列表_反向 | for_users | 用户已登录，在看板视图中 用户已登录，当前处于某看板视图，看板中存在至少一个列表。 | 1. 选择一张包含多张卡片的列表进行隐藏。<br>1. 选择一个不含任何卡片的列表进行隐藏。<br>1. 以仅查看权限的用户身份尝试点击三角形按钮。<br>1. 逐个点击所有列表的 Collapse List 按钮 | 1. 列表折叠后，卡片数量正确显示在折叠后的列表标题旁。<br>1. 列表正常折叠，卡片数量显示为 0 或不显示数量。<br>1. 按钮隐藏或不可点击，或仅影响当前用户本地视图（若仅本地状态）。<br>1. 所有列表仅显示标题栏，看板视图横向收缩 | `docs/For_Users/list.md#List navigation`: "You can hide/unhide all lists (empty or with cards) by clicking on the little triangle button in the top-left corner of the list (right next to its name). This feature is very handy for decluttering your board view and/or hiding unnecesarry lists. Hidden list will have the number of holded cards displayed on them (see screenshot)."<br>`docs/For_Users/list.md#List navigation`: "Click the Collapse/Expand List button to hide or show list contents"<br>`依据通用经验`: 空列表边界、无权限保护。 |
