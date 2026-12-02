# 拖放移动列表位置
by: case_designer, case_prospector
功能点编码: fu-list-move-dnd

## 关联功能
- 编码: fu-list-move-dnd
- 模块: For Users
- 依赖前置功能点: fc-board-view, fu-board-create, fu-list-create

## 前置条件
用户已登录，在看板视图中，且存在至少 2 个列表
用户已登录，当前处于某看板视图，看板中存在至少两个列表，且用户拥有编辑该看板的权限。

## 用例列表

### 在同一看板内拖放移动列表 [正向]
步骤:
1. 在看板视图中，按住目标列表的标题栏区域。
2. 将其拖拽到另一位置后松开鼠标。

预期:
1. 列表在新位置落定。
2. 看板上所有列表按新顺序重新排列。

### 将列表拖到最左侧或最右侧 [边界]
步骤:
1. 将某列表拖拽到看板的最左端。
2. 再将另一列表拖拽到最右端。

预期:
1. 两个列表分别在两端落定，顺序正确。

### 尝试将列表拖到不同看板 [负向]
步骤:
1. 在浏览器中打开两个不同看板（或通过其他方式模拟跨看板拖拽）。
2. 尝试将列表 A 从看板 1 拖拽到看板 2。

预期:
1. 列表无法在看板间移动，松开后列表返回原位或无响应。

### 尝试将列表拖到不同项目 [负向]
步骤:
1. 尝试将列表拖拽到属于另一项目的看板。

预期:
1. 列表无法跨项目移动，松开后返回原位。

### 拖拽列表到目标位置 [正向]
步骤:
1. 在看板视图中，按住某个列表的标题区域
2. 将该列表拖拽到另一个位置
3. 释放鼠标

预期:
1. 列表标题在拖拽时跟随光标移动
2. 目标位置出现占位指示
3. 列表放置在新位置，看板中列表顺序更新

### 将列表移动到最后一个位置 [边界]
步骤:
1. 将第一个列表拖拽到最后一个位置之后

预期:
1. 列表成功放置为最后一个列表
2. 其他列表顺序自动调整

### 尝试将列表拖出看板到侧边栏 [负向]
步骤:
1. 尝试将列表拖拽到侧边栏或其他区域

预期:
1. 列表无法放置在看板区域外，释放后返回原位置或吸附回最近有效位置

## 来源依据
- `docs/For_Users/list.md#List navigation`: "To move list into different spot on the same board, simply drag and drop it where you want. You can't, however, move a list to different board or project."
- `依据通用经验`: 边界位置、跨看板/跨项目限制。
- `docs/For_Users/list.md#List navigation`: "Drag and drop lists to reorder them on the board"
- `依据实测观察`: 列表标题支持拖拽重新排序，不能跨看板移动

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 拖放移动列表位置_正向 | for_users | 用户已登录，在看板视图中，且存在至少 2 个列表 用户已登录，当前处于某看板视图，看板中存在至少两个列表，且用户拥有编辑该看板的权限。 | 1. 在看板视图中，按住目标列表的标题栏区域。<br>2. 将其拖拽到另一位置后松开鼠标。<br>1. 在看板视图中，按住某个列表的标题区域<br>2. 将该列表拖拽到另一个位置<br>3. 释放鼠标 | 1. 列表在新位置落定。<br>2. 看板上所有列表按新顺序重新排列。<br>1. 列表标题在拖拽时跟随光标移动<br>2. 目标位置出现占位指示<br>3. 列表放置在新位置，看板中列表顺序更新 | `docs/For_Users/list.md#List navigation`: "To move list into different spot on the same board, simply drag and drop it where you want. You can't, however, move a list to different board or project."<br>`docs/For_Users/list.md#List navigation`: "Drag and drop lists to reorder them on the board"<br>`依据通用经验`: 边界位置、跨看板/跨项目限制。 |
| 拖放移动列表位置_反向 | for_users | 用户已登录，在看板视图中，且存在至少 2 个列表 用户已登录，当前处于某看板视图，看板中存在至少两个列表，且用户拥有编辑该看板的权限。 | 1. 将某列表拖拽到看板的最左端。<br>2. 再将另一列表拖拽到最右端。<br>1. 在浏览器中打开两个不同看板（或通过其他方式模拟跨看板拖拽）。<br>2. 尝试将列表 A 从看板 1 拖拽到看板 2。<br>1. 尝试将列表拖拽到属于另一项目的看板。<br>1. 将第一个列表拖拽到最后一个位置之后<br>1. 尝试将列表拖拽到侧边栏或其他区域 | 1. 两个列表分别在两端落定，顺序正确。<br>1. 列表无法在看板间移动，松开后列表返回原位或无响应。<br>1. 列表无法跨项目移动，松开后返回原位。<br>1. 列表成功放置为最后一个列表<br>2. 其他列表顺序自动调整<br>1. 列表无法放置在看板区域外，释放后返回原位置或吸附回最近有效位置 | `docs/For_Users/list.md#List navigation`: "To move list into different spot on the same board, simply drag and drop it where you want. You can't, however, move a list to different board or project."<br>`docs/For_Users/list.md#List navigation`: "Drag and drop lists to reorder them on the board"<br>`依据通用经验`: 边界位置、跨看板/跨项目限制。 |
