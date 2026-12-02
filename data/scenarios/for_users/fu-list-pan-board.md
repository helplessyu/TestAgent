# 平移看板视图（Ctrl+Scroll/手形光标）
by: case_designer, case_prospector
功能点编码: fu-list-pan-board

## 关联功能
- 编码: fu-list-pan-board
- 模块: For Users
- 依赖前置功能点: fc-board-view, fu-board-create

## 前置条件
用户已登录，在看板视图中
用户已登录，当前处于某看板视图，且看板中列表数量超出当前浏览器窗口可视范围。

## 用例列表

### 使用 Ctrl+Scroll 平移看板 [正向]
步骤:
1. 按住键盘 Ctrl 键。
2. 使用鼠标滚轮向上或向下滚动。

预期:
1. 看板视图在水平方向上左右平移。
2. 列表从不可见区域进入可视范围。

### 使用手形光标拖动平移 [替代]
步骤:
1. 将鼠标移动到看板空白区域（非列表/卡片区域），等待光标变为手形。
2. 按住鼠标左键并水平拖动。

预期:
1. 看板视图跟随拖动方向平移。
2. 释放鼠标后视图停留在新位置。

### 使用底部滚动条平移 [替代]
步骤:
1. 使用鼠标拖动看板底部的水平滚动条。

预期:
1. 看板视图随滚动条位置变化而平移。

### 列表数量较少无需平移时 [边界]
步骤:
1. 在一个列表数量较少、全部可见的看板中尝试平移。

预期:
1. Ctrl+Scroll 无水平平移效果（或仅有浏览器默认缩放行为）。
2. 底部水平滚动条不可见或已处于最左/最右端。

### 按住 Ctrl + 滚轮平移 [正向]
步骤:
1. 在看板视图中，按住 Ctrl 键
2. 滚动鼠标滚轮
3. 观察看板视图滚动方向

预期:
1. 看板视图水平滚动（而非默认垂直滚动）
2. 列表整体向左/右移动

### 拖拽空白处平移 [替代]
步骤:
1. 在看板视图空白区域（非列表/卡片区域），按住鼠标左键拖拽
2. 观察视图移动

预期:
1. 光标变为手形/抓取图标
2. 拖拽时看板视图跟随移动

### 平移到最左边界 [边界]
步骤:
1. 使用 Ctrl+滚轮或拖拽持续向左平移直到到达最左侧

预期:
1. 看板停止在最左边界，无法再向左移动

### 在平移时点击卡片 [负向]
步骤:
1. 使用 Ctrl+滚轮平移时尝试点击卡片

预期:
1. 平移优先，卡片未被打开

## 来源依据
- `docs/For_Users/list.md#List navigation`: "If you have many lists that don't fit in a browser window, you can move around by using `Ctrl` + `Scroll`, holding on an empty space in the board (when a hand icon is visible) or by using scrollbar at the bottom."
- `依据通用经验`: 无需平移时的边界行为。
- `docs/For_Users/list.md#List navigation`: "You can pan the board using Ctrl + scroll or by dragging with the hand cursor"
- `依据实测观察`: 支持 Ctrl+滚轮水平滚动和拖拽平移

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 平移看板视图（Ctrl+Scroll/手形光标）_正向 | for_users | 用户已登录，在看板视图中 用户已登录，当前处于某看板视图，且看板中列表数量超出当前浏览器窗口可视范围。 | 1. 按住键盘 Ctrl 键。<br>2. 使用鼠标滚轮向上或向下滚动。<br>1. 将鼠标移动到看板空白区域（非列表/卡片区域），等待光标变为手形。<br>2. 按住鼠标左键并水平拖动。<br>1. 使用鼠标拖动看板底部的水平滚动条。<br>1. 在看板视图中，按住 Ctrl 键<br>2. 滚动鼠标滚轮<br>3. 观察看板视图滚动方向<br>1. 在看板视图空白区域（非列表/卡片区域），按住鼠标左键拖拽<br>2. 观察视图移动 | 1. 看板视图在水平方向上左右平移。<br>2. 列表从不可见区域进入可视范围。<br>1. 看板视图跟随拖动方向平移。<br>2. 释放鼠标后视图停留在新位置。<br>1. 看板视图随滚动条位置变化而平移。<br>1. 看板视图水平滚动（而非默认垂直滚动）<br>2. 列表整体向左/右移动<br>1. 光标变为手形/抓取图标<br>2. 拖拽时看板视图跟随移动 | `docs/For_Users/list.md#List navigation`: "If you have many lists that don't fit in a browser window, you can move around by using `Ctrl` + `Scroll`, holding on an empty space in the board (when a hand icon is visible) or by using scrollbar at the bottom."<br>`docs/For_Users/list.md#List navigation`: "You can pan the board using Ctrl + scroll or by dragging with the hand cursor"<br>`依据通用经验`: 无需平移时的边界行为。 |
| 平移看板视图（Ctrl+Scroll/手形光标）_反向 | for_users | 用户已登录，在看板视图中 用户已登录，当前处于某看板视图，且看板中列表数量超出当前浏览器窗口可视范围。 | 1. 在一个列表数量较少、全部可见的看板中尝试平移。<br>1. 使用 Ctrl+滚轮或拖拽持续向左平移直到到达最左侧<br>1. 使用 Ctrl+滚轮平移时尝试点击卡片 | 1. Ctrl+Scroll 无水平平移效果（或仅有浏览器默认缩放行为）。<br>2. 底部水平滚动条不可见或已处于最左/最右端。<br>1. 看板停止在最左边界，无法再向左移动<br>1. 平移优先，卡片未被打开 | `docs/For_Users/list.md#List navigation`: "If you have many lists that don't fit in a browser window, you can move around by using `Ctrl` + `Scroll`, holding on an empty space in the board (when a hand icon is visible) or by using scrollbar at the bottom."<br>`docs/For_Users/list.md#List navigation`: "You can pan the board using Ctrl + scroll or by dragging with the hand cursor"<br>`依据通用经验`: 无需平移时的边界行为。 |
