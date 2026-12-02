# 过滤卡片-Any Match 模式
by: case_designer, case_prospector
功能点编码: fc-board-filter-any-match

## 关联功能
- 编码: fc-board-filter-any-match
- 模块: board
- 依赖前置功能点: fc-board-view

## 前置条件
用户已登录并进入看板主界面，看板中存在多个列表和卡片。
用户已进入看板主界面；已设置至少两个不同类型的过滤条件（如成员+标签）。

## 用例列表

### 启用 Any Match 过滤 [正向]
步骤:
1. 在看板顶部点击 "Any Match [Alt+V]" 启用该模式
2. 在成员过滤中选择成员 A
3. 在标签过滤中选择标签 "Bug"
4. 确认过滤生效

预期:
1. 模式开关变为开启状态
2. 看板显示满足成员 A 或标签 "Bug" 任一条件的卡片
3. 过滤结果数量正确更新

### 关闭 Any Match（默认全匹配） [替代]
步骤:
1. 在已开启 Any Match 的状态下，再次点击关闭
2. 保持已选的成员 A 与标签 "Bug"

预期:
1. 模式开关变为关闭状态
2. 看板仅显示同时满足成员 A 且标签 "Bug" 的卡片
3. 过滤结果数量相应减少

### 单条件时 Any Match 效果 [边界]
步骤:
1. 仅设置一个过滤条件（如仅选成员 A）
2. 开启 Any Match

预期:
1. 看板显示结果与关闭 Any Match 时一致（仅一个条件，不存在"或"差异）
2. 不报错，结果数量一致

### 互斥条件全匹配无结果 [负向]
步骤:
1. 关闭 Any Match
2. 设置两个互斥条件：成员 A 和成员 B（同一张卡片不可能同时分配两人，若系统按此逻辑）
3. 或同时要求标签 "Bug" 与 "Feature"

预期:
1. 看板显示为空状态
2. 过滤结果数量为 0

### 点击 Any Match 切换过滤模式 [正向]
步骤:
1. 在看板主界面点击 "Any Match [Alt+V]" 按钮
2. 在过滤输入框中输入关键词

预期:
1. Any Match 按钮变为激活状态
2. 看板中只显示匹配任一过滤条件的卡片

### 使用快捷键 Alt+V 激活 Any Match [替代]
步骤:
1. 在看板主界面按下键盘快捷键 Alt+V
2. 在过滤输入框中输入关键词

预期:
1. Any Match 模式被激活，按钮状态变为激活
2. 看板中只显示匹配任一过滤条件的卡片

### 在 Any Match 模式下输入无匹配关键词 [边界]
步骤:
1. 点击 "Any Match [Alt+V]" 按钮激活该模式
2. 在过滤输入框中输入一个不存在于任何卡片中的关键词

预期:
1. Any Match 模式保持激活
2. 看板中不显示任何卡片，列表显示为空或显示无匹配提示

### 在 Any Match 模式下清空过滤条件 [边界]
步骤:
1. 在 Any Match 模式下输入过滤关键词
2. 删除过滤输入框中的全部内容

预期:
1. 过滤输入框变为空
2. 看板恢复显示所有卡片

## 测试结果
- by: tester
- 执行日期: 2026-09-20
- 总用例: 8 | 通过: 4 | 失败: 4
- 用例结果:
  - [正向] 启用 Any Match 过滤: 不过（BUG-001: OR逻辑未生效）
  - [替代] 关闭 Any Match: 不过（与开启结果一致，模式切换未影响下拉条件组合）
  - [边界] 单条件时 Any Match 效果: 过
  - [负向] 互斥条件全匹配无结果: 过（AND逻辑下正确，但 Any Match 同样返回0）
  - [正向] 点击 Any Match 切换过滤模式: 部分过（按钮切换正常，文本搜索 case-sensitive）
  - [替代] 使用快捷键 Alt+V 激活 Any Match: 过
  - [边界] 输入无匹配关键词: 过
  - [边界] 清空过滤条件: 过

## 来源依据
- `docs/For_Users/board.md#Board additional options`: Each board comes with separate settings bar, in which you can: See the number of cards after filtering
- `依据通用经验`: Any Match 逻辑边界与互斥条件异常
- `依据实测观察`: 实测观察到看板主界面存在 "Any Match [Alt+V]" 按钮，点击后可激活该过滤模式，与 Match Case 模式互斥。

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 过滤卡片-Any Match 模式_正向 | board | 用户已登录并进入看板主界面，看板中存在多个列表和卡片。 用户已进入看板主界面；已设置至少两个不同类型的过滤条件（如成员+标签）。 | 1. 在看板顶部点击 "Any Match [Alt+V]" 启用该模式<br>2. 在成员过滤中选择成员 A<br>3. 在标签过滤中选择标签 "Bug"<br>4. 确认过滤生效<br>1. 在已开启 Any Match 的状态下，再次点击关闭<br>2. 保持已选的成员 A 与标签 "Bug"<br>1. 在看板主界面点击 "Any Match [Alt+V]" 按钮<br>2. 在过滤输入框中输入关键词<br>1. 在看板主界面按下键盘快捷键 Alt+V<br>2. 在过滤输入框中输入关键词 | 1. 模式开关变为开启状态<br>2. 看板显示满足成员 A 或标签 "Bug" 任一条件的卡片<br>3. 过滤结果数量正确更新<br>1. 模式开关变为关闭状态<br>2. 看板仅显示同时满足成员 A 且标签 "Bug" 的卡片<br>3. 过滤结果数量相应减少<br>1. Any Match 按钮变为激活状态<br>2. 看板中只显示匹配任一过滤条件的卡片<br>1. Any Match 模式被激活，按钮状态变为激活<br>2. 看板中只显示匹配任一过滤条件的卡片 | `docs/For_Users/board.md#Board additional options`: Each board comes with separate settings bar, in which you can: See the number of cards after filtering<br>`依据通用经验`: Any Match 逻辑边界与互斥条件异常 |
| 过滤卡片-Any Match 模式_反向 | board | 用户已登录并进入看板主界面，看板中存在多个列表和卡片。 用户已进入看板主界面；已设置至少两个不同类型的过滤条件（如成员+标签）。 | 1. 仅设置一个过滤条件（如仅选成员 A）<br>2. 开启 Any Match<br>1. 关闭 Any Match<br>2. 设置两个互斥条件：成员 A 和成员 B（同一张卡片不可能同时分配两人，若系统按此逻辑）<br>3. 或同时要求标签 "Bug" 与 "Feature"<br>1. 点击 "Any Match [Alt+V]" 按钮激活该模式<br>2. 在过滤输入框中输入一个不存在于任何卡片中的关键词<br>1. 在 Any Match 模式下输入过滤关键词<br>2. 删除过滤输入框中的全部内容 | 1. 看板显示结果与关闭 Any Match 时一致（仅一个条件，不存在"或"差异）<br>2. 不报错，结果数量一致<br>1. 看板显示为空状态<br>2. 过滤结果数量为 0<br>1. Any Match 模式保持激活<br>2. 看板中不显示任何卡片，列表显示为空或显示无匹配提示<br>1. 过滤输入框变为空<br>2. 看板恢复显示所有卡片 | `docs/For_Users/board.md#Board additional options`: Each board comes with separate settings bar, in which you can: See the number of cards after filtering<br>`依据通用经验`: Any Match 逻辑边界与互斥条件异常 |
