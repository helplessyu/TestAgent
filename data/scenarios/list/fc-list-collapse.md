# 折叠列表
by: case_designer, case_prospector
功能点编码: fc-list-collapse

## 关联功能
- 编码: fc-list-collapse
- 模块: list（列表/泳道）
- 依赖前置功能点: fc-board-view

## 前置条件
- 用户已登录
- 用户已进入看板视图
- 看板内存在至少一个未折叠的列表
用户已登录系统，且具有目标看板的访问权限；看板处于视图模式，目标列表处于展开状态。

## 用例列表

### 折叠包含多张卡片的非空列表 [正向]
步骤:
1. 在看板视图中定位到一个包含多张卡片的非空列表
2. 鼠标悬停并点击该列表左上角（标题旁）的小三角形按钮

预期:
1. 列表立即收缩为折叠状态，列表宽度变小
2. 折叠后的列表栏上清晰显示其包含的卡片总数量
3. 列表内的所有卡片内容不再可见，列表标题保持可见
4. 小三角形按钮方向改变（如下指变为右指），提示当前处于折叠状态

### 折叠空列表 [正向]
步骤:
1. 在看板视图中定位到一个不含任何卡片的空列表
2. 点击该列表左上角的小三角形按钮

预期:
1. 列表收缩为折叠状态
2. 折叠栏上显示卡片数量为 0
3. 列表区域显著缩小，列表标题保持可见，无异常报错

### 折叠仅含 1 张卡片的列表 [边界]
步骤:
1. 定位到一个恰好只包含 1 张卡片的列表
2. 点击小三角形按钮进行折叠操作

预期:
1. 列表成功进入折叠状态
2. 折叠栏上准确显示数字 1
3. 不发生界面渲染异常、数据错位或计数错误

### 无权限用户尝试折叠列表 [负向]
步骤:
1. 以仅具有只读权限的用户身份进入包含目标列表的看板
2. 观察列表左上角是否存在小三角形折叠按钮，若存在则尝试点击

预期:
1. 列表始终保持展开状态，不发生折叠
2. 折叠按钮对只读用户不可见，或点击后无响应且系统给出权限不足提示

### 网络异常状态下点击折叠按钮 [负向]
步骤:
1. 以具有编辑权限的用户进入看板视图并定位目标列表
2. 模拟或制造网络中断、高延迟或连接超时状态
3. 点击小三角形按钮尝试折叠列表

预期:
1. 列表界面可能短暂出现折叠动画，但随后恢复为展开状态
2. 系统提示网络连接异常或操作失败信息
3. 网络恢复后，列表状态与操作前一致，未产生脏数据或状态错乱

### 折叠有卡片的列表 [正向]
步骤:
1. 进入看板视图，定位到包含卡片的列表（如 "Getting Started"）
2. 点击列表标题旁的 "Collapse List" 按钮

预期:
1. 列表由展开状态变为折叠状态
2. 折叠后列表显示为紧凑形式：包含 "Expand List" 按钮、列表名称、卡片数量
3. 折叠后仍显示 "Add Card" 按钮
4. 页面其他列表位置保持不变

### 折叠空列表（0 张卡片） [边界]
步骤:
1. 进入看板视图，定位到包含 0 张卡片的列表（如 "Done"）
2. 点击列表标题旁的 "Collapse List" 按钮

预期:
1. 列表由展开状态变为折叠状态
2. 折叠后显示为："Expand List" + 列表名称 + "0 cards" + "Add Card"
3. 空列表的折叠行为与有卡片列表一致

## 来源依据
- `docs/For_Users/list.md#You can hide/unhide all lists (empty or with cards) by clicking on the little triangle button in the top-left corner of the list (right next to its name).`: You can hide/unhide all lists (empty or with cards) by clicking on the little triangle button in the top-left corner of the list (right next to its name).
- `docs/For_Users/list.md#Hidden list will have the number of holded cards displayed on them`: Hidden list will have the number of holded cards displayed on them
- `依据通用经验`: 适用于无权限操作、网络异常场景
- `依据实测观察`
- `依据通用经验`

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 折叠列表_正向 | list | - 用户已登录 - 用户已进入看板视图 - 看板内存在至少一个未折叠的列表 用户已登录系统，且具有目标看板的访问权限；看板处于视图模式，目标列表处于展开状态。 | 1. 在看板视图中定位到一个包含多张卡片的非空列表<br>2. 鼠标悬停并点击该列表左上角（标题旁）的小三角形按钮<br>1. 在看板视图中定位到一个不含任何卡片的空列表<br>2. 点击该列表左上角的小三角形按钮<br>1. 进入看板视图，定位到包含卡片的列表（如 "Getting Started"）<br>2. 点击列表标题旁的 "Collapse List" 按钮 | 1. 列表立即收缩为折叠状态，列表宽度变小<br>2. 折叠后的列表栏上清晰显示其包含的卡片总数量<br>3. 列表内的所有卡片内容不再可见，列表标题保持可见<br>4. 小三角形按钮方向改变（如下指变为右指），提示当前处于折叠状态<br>1. 列表收缩为折叠状态<br>2. 折叠栏上显示卡片数量为 0<br>3. 列表区域显著缩小，列表标题保持可见，无异常报错<br>1. 列表由展开状态变为折叠状态<br>2. 折叠后列表显示为紧凑形式：包含 "Expand List" 按钮、列表名称、卡片数量<br>3. 折叠后仍显示 "Add Card" 按钮<br>4. 页面其他列表位置保持不变 | `docs/For_Users/list.md#You can hide/unhide all lists (empty or with cards) by clicking on the little triangle button in the top-left corner of the list (right next to its name).`: You can hide/unhide all lists (empty or with cards) by clicking on the little triangle button in the top-left corner of the list (right next to its name).<br>`docs/For_Users/list.md#Hidden list will have the number of holded cards displayed on them`: Hidden list will have the number of holded cards displayed on them<br>`依据通用经验`: 适用于无权限操作、网络异常场景<br>`依据通用经验` |
| 折叠列表_反向 | list | - 用户已登录 - 用户已进入看板视图 - 看板内存在至少一个未折叠的列表 用户已登录系统，且具有目标看板的访问权限；看板处于视图模式，目标列表处于展开状态。 | 1. 定位到一个恰好只包含 1 张卡片的列表<br>2. 点击小三角形按钮进行折叠操作<br>1. 以仅具有只读权限的用户身份进入包含目标列表的看板<br>2. 观察列表左上角是否存在小三角形折叠按钮，若存在则尝试点击<br>1. 以具有编辑权限的用户进入看板视图并定位目标列表<br>2. 模拟或制造网络中断、高延迟或连接超时状态<br>3. 点击小三角形按钮尝试折叠列表<br>1. 进入看板视图，定位到包含 0 张卡片的列表（如 "Done"）<br>2. 点击列表标题旁的 "Collapse List" 按钮 | 1. 列表成功进入折叠状态<br>2. 折叠栏上准确显示数字 1<br>3. 不发生界面渲染异常、数据错位或计数错误<br>1. 列表始终保持展开状态，不发生折叠<br>2. 折叠按钮对只读用户不可见，或点击后无响应且系统给出权限不足提示<br>1. 列表界面可能短暂出现折叠动画，但随后恢复为展开状态<br>2. 系统提示网络连接异常或操作失败信息<br>3. 网络恢复后，列表状态与操作前一致，未产生脏数据或状态错乱<br>1. 列表由展开状态变为折叠状态<br>2. 折叠后显示为："Expand List" + 列表名称 + "0 cards" + "Add Card"<br>3. 空列表的折叠行为与有卡片列表一致 | `docs/For_Users/list.md#You can hide/unhide all lists (empty or with cards) by clicking on the little triangle button in the top-left corner of the list (right next to its name).`: You can hide/unhide all lists (empty or with cards) by clicking on the little triangle button in the top-left corner of the list (right next to its name).<br>`docs/For_Users/list.md#Hidden list will have the number of holded cards displayed on them`: Hidden list will have the number of holded cards displayed on them<br>`依据通用经验`: 适用于无权限操作、网络异常场景<br>`依据通用经验` |
