# 在列表内滚动卡片
by: case_designer, case_prospector
功能点编码: fu-list-scroll-cards

## 关联功能
- 编码: fu-list-scroll-cards
- 模块: For Users
- 依赖前置功能点: fc-board-view, fu-board-create, fu-list-create

## 前置条件
用户已登录，在看板视图中，且列表内卡片数量超过可视区域
用户已登录，当前处于某看板视图，且某列表中的卡片数量超出该列表的可视高度。

## 用例列表

### 使用鼠标滚轮滚动卡片 [正向]
步骤:
1. 将鼠标悬停在卡片数量较多的列表上方。
2. 使用鼠标滚轮向上或向下滚动。

预期:
1. 列表内的卡片随滚轮方向上下滚动。
2. 隐藏在上/下方的卡片进入可视范围。

### 使用列表右侧滚动条滚动 [替代]
步骤:
1. 点击列表右侧的垂直滚动条并拖动。

预期:
1. 列表内卡片随滚动条位置变化而上下移动。

### 列表卡片较少无需滚动时 [边界]
步骤:
1. 将鼠标悬停在卡片数量较少、全部可见的列表上方并滚动滚轮。

预期:
1. 列表内卡片无滚动效果（或仅有浏览器默认页面滚动）。
2. 右侧垂直滚动条不可见。

### 在列表内滚轮滚动 [正向]
步骤:
1. 将鼠标悬停在卡片较多的列表区域
2. 使用鼠标滚轮上下滚动

预期:
1. 列表内卡片垂直滚动
2. 其他列表保持不动

### 滚动到空列表 [边界]
步骤:
1. 在一个空列表（0 cards）内尝试滚动

预期:
1. 无滚动条，滚轮操作无可见变化

## 来源依据
- `docs/For_Users/list.md#List navigation`: "If the list is full of cards, you can scroll through them using mouse scroll (while hovering over the list) or with scrollbar at the right side of the list."
- `依据通用经验`: 无需滚动时的边界行为。
- `docs/For_Users/list.md#List navigation`: "Scroll within a list to navigate through its cards"
- `依据实测观察`: 列表内部有独立滚动区域

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 在列表内滚动卡片_正向 | for_users | 用户已登录，在看板视图中，且列表内卡片数量超过可视区域 用户已登录，当前处于某看板视图，且某列表中的卡片数量超出该列表的可视高度。 | 1. 将鼠标悬停在卡片数量较多的列表上方。<br>2. 使用鼠标滚轮向上或向下滚动。<br>1. 点击列表右侧的垂直滚动条并拖动。<br>1. 将鼠标悬停在卡片较多的列表区域<br>2. 使用鼠标滚轮上下滚动 | 1. 列表内的卡片随滚轮方向上下滚动。<br>2. 隐藏在上/下方的卡片进入可视范围。<br>1. 列表内卡片随滚动条位置变化而上下移动。<br>1. 列表内卡片垂直滚动<br>2. 其他列表保持不动 | `docs/For_Users/list.md#List navigation`: "If the list is full of cards, you can scroll through them using mouse scroll (while hovering over the list) or with scrollbar at the right side of the list."<br>`docs/For_Users/list.md#List navigation`: "Scroll within a list to navigate through its cards"<br>`依据通用经验`: 无需滚动时的边界行为。 |
| 在列表内滚动卡片_反向 | for_users | 用户已登录，在看板视图中，且列表内卡片数量超过可视区域 用户已登录，当前处于某看板视图，且某列表中的卡片数量超出该列表的可视高度。 | 1. 将鼠标悬停在卡片数量较少、全部可见的列表上方并滚动滚轮。<br>1. 在一个空列表（0 cards）内尝试滚动 | 1. 列表内卡片无滚动效果（或仅有浏览器默认页面滚动）。<br>2. 右侧垂直滚动条不可见。<br>1. 无滚动条，滚轮操作无可见变化 | `docs/For_Users/list.md#List navigation`: "If the list is full of cards, you can scroll through them using mouse scroll (while hovering over the list) or with scrollbar at the right side of the list."<br>`docs/For_Users/list.md#List navigation`: "Scroll within a list to navigate through its cards"<br>`依据通用经验`: 无需滚动时的边界行为。 |
