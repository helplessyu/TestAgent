# 重新排序项目内看板
by: case_designer, case_prospector
功能点编码: fu-board-reorder

## 关联功能
- 编码: fu-board-reorder
- 模块: For Users
- 依赖前置功能点: fc-board-view

## 前置条件
用户已登录且已进入某看板视图；当前项目中存在至少两个看板；当前用户具有 Project manager 权限。
用户已登录，且当前项目内至少存在两个看板

## 用例列表

### 拖拽重新排序看板 [正向]
步骤:
1. 在侧栏中，将鼠标悬停在某一看板名称上。
2. 出现双箭头拖拽按钮（位于看板名称左侧），点击并按住该按钮。
3. 拖动看板到目标位置（上下移动）。
4. 松开鼠标完成排序。

预期:
1. 悬停看板名称后，左侧出现双箭头拖拽图标。
2. 拖拽过程中，看板在侧栏中实时跟随鼠标移动，其他看板自动让位。
3. 松开后看板固定在新位置，且项目内所有用户看到一致的顺序。

### 将看板移至项目顶部 [替代]
步骤:
1. 拖拽某一看板至该项目看板列表的最顶端。
2. 松开鼠标。

预期:
1. 看板被放置到最顶部，原顶部看板下移。
2. 排序结果持久化，刷新页面后顺序不变。

### 将看板移至项目底部 [替代]
步骤:
1. 拖拽某一看板至该项目看板列表的最底端。
2. 松开鼠标。

预期:
1. 看板被放置到最底部，原底部看板上移。
2. 排序结果持久化。

### 项目中只有一个看板时尝试排序 [边界]
步骤:
1. 进入一个仅包含一个看板的项目。
2. 悬停侧栏看板名称。

预期:
1. 双箭头拖拽按钮可能出现但无法拖拽（无其他看板可供交换位置）。
2. 或拖拽按钮不显示。

### 非 Project manager 尝试排序 [负向]
步骤:
1. 以 Editor/Commenter/Viewer 角色登录。
2. 悬停侧栏看板名称。

预期:
1. 双箭头拖拽按钮不可见。
2. 无法拖拽改变看板顺序。

### 拖拽重新排序看板 [正向] （来自 case_prospector）
步骤:
1. 在看板侧边栏点击 "Reorder boards within the project" 按钮
2. 在弹出的排序界面中，拖拽看板 A 到看板 B 之前
3. 确认排序

预期:
1. 排序界面关闭，侧边栏中看板顺序按拖拽结果更新
2. 刷新页面后顺序保持

### 仅有一个看板时点击重排 [边界]
步骤:
1. 确保当前项目只有一个看板
2. 点击 "Reorder boards within the project"

预期:
1. 系统提示无可重排的看板，或按钮置灰/无反应

### 取消重排操作 [替代]
步骤:
1. 点击 "Reorder boards within the project"
2. 拖拽看板改变顺序
3. 点击 Cancel 或关闭弹窗

预期:
1. 排序界面关闭，看板顺序保持原状

## 来源依据
- `docs/For_Users/board.md#Board additional options`: "You can also change the order of the board within the project after clicking and holding the two arrows button that will appear on the left of the board name."
- `docs/For_Users/board.md#Board additional options`: 涉及看板附加选项
- `依据实测观察`: 侧边栏显示 "Reorder boards within the project" 按钮；单看板时点击无可见反应

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 重新排序项目内看板_正向 | for_users | 用户已登录且已进入某看板视图；当前项目中存在至少两个看板；当前用户具有 Project manager 权限。 用户已登录，且当前项目内至少存在两个看板 | 1. 在侧栏中，将鼠标悬停在某一看板名称上。<br>2. 出现双箭头拖拽按钮（位于看板名称左侧），点击并按住该按钮。<br>3. 拖动看板到目标位置（上下移动）。<br>4. 松开鼠标完成排序。<br>1. 拖拽某一看板至该项目看板列表的最顶端。<br>2. 松开鼠标。<br>1. 拖拽某一看板至该项目看板列表的最底端。<br>2. 松开鼠标。<br>1. 在看板侧边栏点击 "Reorder boards within the project" 按钮<br>2. 在弹出的排序界面中，拖拽看板 A 到看板 B 之前<br>3. 确认排序<br>1. 点击 "Reorder boards within the project"<br>2. 拖拽看板改变顺序<br>3. 点击 Cancel 或关闭弹窗 | 1. 悬停看板名称后，左侧出现双箭头拖拽图标。<br>2. 拖拽过程中，看板在侧栏中实时跟随鼠标移动，其他看板自动让位。<br>3. 松开后看板固定在新位置，且项目内所有用户看到一致的顺序。<br>1. 看板被放置到最顶部，原顶部看板下移。<br>2. 排序结果持久化，刷新页面后顺序不变。<br>1. 看板被放置到最底部，原底部看板上移。<br>2. 排序结果持久化。<br>1. 排序界面关闭，侧边栏中看板顺序按拖拽结果更新<br>2. 刷新页面后顺序保持<br>1. 排序界面关闭，看板顺序保持原状 | `docs/For_Users/board.md#Board additional options`: "You can also change the order of the board within the project after clicking and holding the two arrows button that will appear on the left of the board name."<br>`docs/For_Users/board.md#Board additional options`: 涉及看板附加选项 |
| 重新排序项目内看板_反向 | for_users | 用户已登录且已进入某看板视图；当前项目中存在至少两个看板；当前用户具有 Project manager 权限。 用户已登录，且当前项目内至少存在两个看板 | 1. 进入一个仅包含一个看板的项目。<br>2. 悬停侧栏看板名称。<br>1. 以 Editor/Commenter/Viewer 角色登录。<br>2. 悬停侧栏看板名称。<br>1. 确保当前项目只有一个看板<br>2. 点击 "Reorder boards within the project" | 1. 双箭头拖拽按钮可能出现但无法拖拽（无其他看板可供交换位置）。<br>2. 或拖拽按钮不显示。<br>1. 双箭头拖拽按钮不可见。<br>2. 无法拖拽改变看板顺序。<br>1. 系统提示无可重排的看板，或按钮置灰/无反应 | `docs/For_Users/board.md#Board additional options`: "You can also change the order of the board within the project after clicking and holding the two arrows button that will appear on the left of the board name."<br>`docs/For_Users/board.md#Board additional options`: 涉及看板附加选项 |
