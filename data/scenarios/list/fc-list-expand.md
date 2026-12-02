# 展开已折叠的列表
by: case_designer, case_prospector
功能点编码: fc-list-expand

## 关联功能
- 编码: fc-list-expand
- 模块: list（列表/泳道）
- 依赖前置功能点: fc-board-view

## 前置条件
- 用户已登录
- 用户已进入看板视图
- 看板内存在至少一个已折叠的列表
用户已登录系统，且具有目标看板的访问权限；看板中存在至少一个已处于折叠状态的列表。

## 用例列表

### 展开包含多张卡片的已折叠列表 [正向]
步骤:
1. 在看板视图中定位到一个已折叠且包含多张卡片的列表（确认折叠栏上显示卡片数量大于 0）
2. 点击该列表折叠栏左上角的小三角形按钮

预期:
1. 列表立即展开为正常宽度状态
2. 列表内所有卡片重新可见并按原有的上下顺序排列
3. 小三角形按钮方向恢复为展开状态指示（如右指变为下指）
4. 折叠状态下显示的卡片数量标识消失或不再作为折叠指示

### 展开空的已折叠列表 [正向]
步骤:
1. 在看板视图中定位到一个已折叠的空列表（折叠栏上显示数量 0）
2. 点击该列表折叠栏上的小三角形按钮

预期:
1. 列表展开为正常的空列表状态，宽度恢复
2. 列表内无卡片，显示为空白内容区域或保留"Add Card"占位入口
3. 小三角形按钮方向恢复为展开状态指示

### 展开包含大量卡片的列表并验证滚动 [边界]
步骤:
1. 定位到一个已折叠且包含大量卡片（如超过 50 张）的列表
2. 点击小三角形按钮展开列表
3. 在展开的列表区域内使用鼠标滚轮或拖动滚动条浏览卡片

预期:
1. 列表成功展开，宽度恢复正常
2. 大量卡片按顺序逐行加载并可见，无白屏或缺失
3. 列表右侧或内部滚动条正常工作，可平滑滚动浏览至最后一张卡片
4. 展开过程无显著性能卡顿、界面闪烁或渲染异常

### 无权限用户尝试展开列表 [负向]
步骤:
1. 以只读权限用户身份进入包含已折叠列表的看板
2. 观察已折叠列表上是否存在展开按钮，若存在则尝试点击

预期:
1. 已折叠列表始终保持折叠状态，不发生展开
2. 展开按钮对只读用户不可见，或点击后无响应且系统提示权限不足

### 在网络异常状态下点击展开按钮 [负向]
步骤:
1. 以具有编辑权限的用户进入看板并定位已折叠列表
2. 模拟或制造网络中断、高延迟或连接超时状态
3. 点击小三角形按钮尝试展开列表

预期:
1. 列表界面可能短暂出现展开动画，但随后恢复为折叠状态
2. 系统给出网络连接异常或操作失败的明确提示
3. 网络恢复后列表状态与操作前一致，未产生脏数据或卡片丢失

### 展开有卡片的已折叠列表 [正向]
步骤:
1. 进入看板视图，定位到已折叠的列表（如 "Collapsed list"，包含 1 张卡片）
2. 点击列表标题旁的 "Expand List" 按钮

预期:
1. 列表由折叠状态变为展开状态
2. 列表内所有卡片可见
3. 按钮由 "Expand List" 变为 "Collapse List"
4. 页面其他列表位置保持不变

### 展开空列表（0 张卡片） [边界]
步骤:
1. 进入看板视图，定位到已折叠的空列表（如 "Empty collapsed list"，包含 0 张卡片）
2. 点击列表标题旁的 "Expand List" 按钮

预期:
1. 列表由折叠状态变为展开状态
2. 列表内无卡片，仅显示 "Add Card" 按钮
3. 按钮由 "Expand List" 变为 "Collapse List"
4. 空列表的展开行为与有卡片列表一致

### 重复展开已展开列表 [负向]
步骤:
1. 进入看板视图，定位到已展开的列表
2. 观察列表标题旁的按钮

预期:
1. 已展开的列表只显示 "Collapse List" 按钮
2. 不存在 "Expand List" 按钮，无法重复展开

## 来源依据
- `docs/For_Users/list.md#You can hide/unhide all lists (empty or with cards) by clicking on the little triangle button in the top-left corner of the list (right next to its name).`: You can hide/unhide all lists (empty or with cards) by clicking on the little triangle button in the top-left corner of the list (right next to its name).
- `docs/For_Users/list.md#Hidden list will have the number of holded cards displayed on them`: Hidden list will have the number of holded cards displayed on them
- `docs/For_Users/list.md#If the list is full of cards, you can scroll through them using mouse scroll (while hovering over the list) or with scrollbar at the right side of the list.`: If the list is full of cards, you can scroll through them using mouse scroll (while hovering over the list) or with scrollbar at the right side of the list.
- `依据通用经验`: 适用于无权限操作、网络异常场景
- `依据实测观察`
- `依据通用经验`

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 展开已折叠的列表_正向 | list | - 用户已登录 - 用户已进入看板视图 - 看板内存在至少一个已折叠的列表 用户已登录系统，且具有目标看板的访问权限；看板中存在至少一个已处于折叠状态的列表。 | 1. 在看板视图中定位到一个已折叠且包含多张卡片的列表（确认折叠栏上显示卡片数量大于 0）<br>2. 点击该列表折叠栏左上角的小三角形按钮<br>1. 在看板视图中定位到一个已折叠的空列表（折叠栏上显示数量 0）<br>2. 点击该列表折叠栏上的小三角形按钮<br>1. 进入看板视图，定位到已折叠的列表（如 "Collapsed list"，包含 1 张卡片）<br>2. 点击列表标题旁的 "Expand List" 按钮 | 1. 列表立即展开为正常宽度状态<br>2. 列表内所有卡片重新可见并按原有的上下顺序排列<br>3. 小三角形按钮方向恢复为展开状态指示（如右指变为下指）<br>4. 折叠状态下显示的卡片数量标识消失或不再作为折叠指示<br>1. 列表展开为正常的空列表状态，宽度恢复<br>2. 列表内无卡片，显示为空白内容区域或保留"Add Card"占位入口<br>3. 小三角形按钮方向恢复为展开状态指示<br>1. 列表由折叠状态变为展开状态<br>2. 列表内所有卡片可见<br>3. 按钮由 "Expand List" 变为 "Collapse List"<br>4. 页面其他列表位置保持不变 | `docs/For_Users/list.md#You can hide/unhide all lists (empty or with cards) by clicking on the little triangle button in the top-left corner of the list (right next to its name).`: You can hide/unhide all lists (empty or with cards) by clicking on the little triangle button in the top-left corner of the list (right next to its name).<br>`docs/For_Users/list.md#Hidden list will have the number of holded cards displayed on them`: Hidden list will have the number of holded cards displayed on them<br>`docs/For_Users/list.md#If the list is full of cards, you can scroll through them using mouse scroll (while hovering over the list) or with scrollbar at the right side of the list.`: If the list is full of cards, you can scroll through them using mouse scroll (while hovering over the list) or with scrollbar at the right side of the list.<br>`依据通用经验`: 适用于无权限操作、网络异常场景<br>`依据通用经验` |
| 展开已折叠的列表_反向 | list | - 用户已登录 - 用户已进入看板视图 - 看板内存在至少一个已折叠的列表 用户已登录系统，且具有目标看板的访问权限；看板中存在至少一个已处于折叠状态的列表。 | 1. 定位到一个已折叠且包含大量卡片（如超过 50 张）的列表<br>2. 点击小三角形按钮展开列表<br>3. 在展开的列表区域内使用鼠标滚轮或拖动滚动条浏览卡片<br>1. 以只读权限用户身份进入包含已折叠列表的看板<br>2. 观察已折叠列表上是否存在展开按钮，若存在则尝试点击<br>1. 以具有编辑权限的用户进入看板并定位已折叠列表<br>2. 模拟或制造网络中断、高延迟或连接超时状态<br>3. 点击小三角形按钮尝试展开列表<br>1. 进入看板视图，定位到已折叠的空列表（如 "Empty collapsed list"，包含 0 张卡片）<br>2. 点击列表标题旁的 "Expand List" 按钮<br>1. 进入看板视图，定位到已展开的列表<br>2. 观察列表标题旁的按钮 | 1. 列表成功展开，宽度恢复正常<br>2. 大量卡片按顺序逐行加载并可见，无白屏或缺失<br>3. 列表右侧或内部滚动条正常工作，可平滑滚动浏览至最后一张卡片<br>4. 展开过程无显著性能卡顿、界面闪烁或渲染异常<br>1. 已折叠列表始终保持折叠状态，不发生展开<br>2. 展开按钮对只读用户不可见，或点击后无响应且系统提示权限不足<br>1. 列表界面可能短暂出现展开动画，但随后恢复为折叠状态<br>2. 系统给出网络连接异常或操作失败的明确提示<br>3. 网络恢复后列表状态与操作前一致，未产生脏数据或卡片丢失<br>1. 列表由折叠状态变为展开状态<br>2. 列表内无卡片，仅显示 "Add Card" 按钮<br>3. 按钮由 "Expand List" 变为 "Collapse List"<br>4. 空列表的展开行为与有卡片列表一致<br>1. 已展开的列表只显示 "Collapse List" 按钮<br>2. 不存在 "Expand List" 按钮，无法重复展开 | `docs/For_Users/list.md#You can hide/unhide all lists (empty or with cards) by clicking on the little triangle button in the top-left corner of the list (right next to its name).`: You can hide/unhide all lists (empty or with cards) by clicking on the little triangle button in the top-left corner of the list (right next to its name).<br>`docs/For_Users/list.md#Hidden list will have the number of holded cards displayed on them`: Hidden list will have the number of holded cards displayed on them<br>`docs/For_Users/list.md#If the list is full of cards, you can scroll through them using mouse scroll (while hovering over the list) or with scrollbar at the right side of the list.`: If the list is full of cards, you can scroll through them using mouse scroll (while hovering over the list) or with scrollbar at the right side of the list.<br>`依据通用经验`: 适用于无权限操作、网络异常场景<br>`依据通用经验` |
