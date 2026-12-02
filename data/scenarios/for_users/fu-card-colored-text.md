# 添加彩色文本
by: case_designer, case_prospector
功能点编码: fu-card-colored-text

## 关联功能
- 编码: fu-card-colored-text
- 模块: For Users
- 依赖前置功能点: fc-board-view, fu-list-create, fc-card-open-detail

## 前置条件
用户已登录且已进入某看板视图；当前卡片详情已打开；正在编辑 Description 或 Comment 等文本区域。
用户已登录，且已进入卡片详情视图的 Description 编辑模式

## 用例列表

### 通过按钮选择颜色添加彩色文本 [正向]
步骤:
1. 在卡片详情 Description 或 Comment 文本编辑器中，选中一段文本。
2. 点击编辑器工具栏中的 "Add colored text" 按钮。
3. 在弹出的颜色选择器中，选择一种颜色（如 red）。
4. 点击确认。

预期:
1. 编辑器工具栏显示 "Add colored text" 按钮。
2. 颜色选择器弹出，列出可用颜色（black, grey, white, brown, red, purple, pink, green, lime, yellow, blue, cyan, orange）。
3. 选中颜色后，文本被包裹在对应的颜色标记中（如 `<!--red-->text<!--red-end-->`）。
4. 预览模式下文本显示为所选颜色。

### 手动输入颜色标签添加彩色文本 [替代]
步骤:
1. 在文本编辑器中直接输入颜色标记语法，如 `<!--red-->This is red<!--red-end-->`。

预期:
1. 文本编辑器识别该语法，在预览/保存后文本显示为红色。
2. 颜色标记语法与按钮选择结果一致。

### 使用无效颜色名 [边界]
步骤:
1. 手动输入不存在的颜色名，如 `<!--invalid_color-->text<!--invalid_color-end-->`。
2. 保存并查看预览。

预期:
1. 系统不识别无效颜色名，文本保持默认颜色或标记以纯文本形式显示。
2. 不会导致编辑器崩溃。

### 在未编辑模式下尝试添加彩色文本 [负向]
步骤:
1. 在卡片详情中切换到 Preview 模式（ctrl + 9）。
2. 查看 "Add colored text" 按钮状态。

预期:
1. 预览模式下编辑器工具栏禁用或隐藏，无法添加彩色文本。
2. 必须先切换到 Edit/Live 模式才能使用颜色功能。

### 为文本设置红色 [正向]
步骤:
1. 打开卡片详情视图
2. 点击 Description 区域进入编辑模式
3. 在工具栏点击 "Add colored text" 按钮
4. 在弹出的颜色面板中选择红色
5. 输入文本 "Important"
6. 点击 "Save" 保存

预期:
1. Description 区域显示红色文本 "Important"
2. 保存后再次打开卡片，颜色保持

### 为文本设置不同颜色 [替代]
步骤:
1. 进入 Description 编辑模式
2. 分别选择绿色、蓝色、橙色等不同颜色输入文本
3. 保存

预期:
1. 各段文本按选择的颜色显示
2. 颜色面板包含 black, grey, white, brown, red, purple, pink, green, lime, yellow, blue, cyan, orange

### 修改已有彩色文本的颜色 [替代]
步骤:
1. 选中已有的红色文本
2. 再次点击 "Add colored text"
3. 选择另一种颜色（如蓝色）
4. 保存

预期:
1. 文本颜色从红色变为蓝色

### 同时设置多种颜色 [边界]
步骤:
1. 输入一段文本，将前半部分设为红色
2. 将后半部分设为绿色
3. 保存

预期:
1. 同一段文本中前半部分显示红色，后半部分显示绿色

### 在彩色文本中插入普通文本 [边界]
步骤:
1. 输入红色文本
2. 在红色文本中间继续输入未设置颜色的文本
3. 保存

预期:
1. 未设置颜色的文本显示为默认黑色，不影响前后红色文本

## 来源依据
- `docs/For_Users/card.md#Text editor`: "**Add colored text** - use button to select desired color or type in color name like in the example: `<!--black-->This text wil be black<!--black-end-->`"
- `docs/For_Users/card.md#Text editor`: "available colors: black, grey, white, brown, red, purple, pink, green, lime, yellow, blue, cyan, orange."
- `docs/For_Users/card.md#Text editor`: "View options: - Edit code (ctrl + 7) - Live code (ctrl + 8) - Preview code (ctrl + 9)"
- `docs/For_Users/card.md#Card description`: "All modifications are done using toolbar. In order to format text, select it and apply one of the options. You can also click on them to use defaults. For example, clicking on `+ Add colored text` will create red text by default."
- `依据实测观察`: 颜色面板包含 13 种颜色（black, grey, white, brown, red, purple, pink, green, lime, yellow, blue, cyan, orange）；点击颜色后输入文本即应用该颜色

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 添加彩色文本_正向 | for_users | 用户已登录且已进入某看板视图；当前卡片详情已打开；正在编辑 Description 或 Comment 等文本区域。 用户已登录，且已进入卡片详情视图的 Description 编辑模式 | 1. 在卡片详情 Description 或 Comment 文本编辑器中，选中一段文本。<br>2. 点击编辑器工具栏中的 "Add colored text" 按钮。<br>3. 在弹出的颜色选择器中，选择一种颜色（如 red）。<br>4. 点击确认。<br>1. 在文本编辑器中直接输入颜色标记语法，如 `＜!--red--＞This is red＜!--red-end--＞`。<br>1. 打开卡片详情视图<br>2. 点击 Description 区域进入编辑模式<br>3. 在工具栏点击 "Add colored text" 按钮<br>4. 在弹出的颜色面板中选择红色<br>5. 输入文本 "Important"<br>6. 点击 "Save" 保存<br>1. 进入 Description 编辑模式<br>2. 分别选择绿色、蓝色、橙色等不同颜色输入文本<br>3. 保存<br>1. 选中已有的红色文本<br>2. 再次点击 "Add colored text"<br>3. 选择另一种颜色（如蓝色）<br>4. 保存 | 1. 编辑器工具栏显示 "Add colored text" 按钮。<br>2. 颜色选择器弹出，列出可用颜色（black, grey, white, brown, red, purple, pink, green, lime, yellow, blue, cyan, orange）。<br>3. 选中颜色后，文本被包裹在对应的颜色标记中（如 `＜!--red--＞text＜!--red-end--＞`）。<br>4. 预览模式下文本显示为所选颜色。<br>1. 文本编辑器识别该语法，在预览/保存后文本显示为红色。<br>2. 颜色标记语法与按钮选择结果一致。<br>1. Description 区域显示红色文本 "Important"<br>2. 保存后再次打开卡片，颜色保持<br>1. 各段文本按选择的颜色显示<br>2. 颜色面板包含 black, grey, white, brown, red, purple, pink, green, lime, yellow, blue, cyan, orange<br>1. 文本颜色从红色变为蓝色 | `docs/For_Users/card.md#Text editor`: "**Add colored text** - use button to select desired color or type in color name like in the example: `＜!--black--＞This text wil be black＜!--black-end--＞`"<br>`docs/For_Users/card.md#Text editor`: "available colors: black, grey, white, brown, red, purple, pink, green, lime, yellow, blue, cyan, orange."<br>`docs/For_Users/card.md#Text editor`: "View options: - Edit code (ctrl + 7) - Live code (ctrl + 8) - Preview code (ctrl + 9)"<br>`docs/For_Users/card.md#Card description`: "All modifications are done using toolbar. In order to format text, select it and apply one of the options. You can also click on them to use defaults. For example, clicking on `+ Add colored text` will create red text by default." |
| 添加彩色文本_反向 | for_users | 用户已登录且已进入某看板视图；当前卡片详情已打开；正在编辑 Description 或 Comment 等文本区域。 用户已登录，且已进入卡片详情视图的 Description 编辑模式 | 1. 手动输入不存在的颜色名，如 `＜!--invalid_color--＞text＜!--invalid_color-end--＞`。<br>2. 保存并查看预览。<br>1. 在卡片详情中切换到 Preview 模式（ctrl + 9）。<br>2. 查看 "Add colored text" 按钮状态。<br>1. 输入一段文本，将前半部分设为红色<br>2. 将后半部分设为绿色<br>3. 保存<br>1. 输入红色文本<br>2. 在红色文本中间继续输入未设置颜色的文本<br>3. 保存 | 1. 系统不识别无效颜色名，文本保持默认颜色或标记以纯文本形式显示。<br>2. 不会导致编辑器崩溃。<br>1. 预览模式下编辑器工具栏禁用或隐藏，无法添加彩色文本。<br>2. 必须先切换到 Edit/Live 模式才能使用颜色功能。<br>1. 同一段文本中前半部分显示红色，后半部分显示绿色<br>1. 未设置颜色的文本显示为默认黑色，不影响前后红色文本 | `docs/For_Users/card.md#Text editor`: "**Add colored text** - use button to select desired color or type in color name like in the example: `＜!--black--＞This text wil be black＜!--black-end--＞`"<br>`docs/For_Users/card.md#Text editor`: "available colors: black, grey, white, brown, red, purple, pink, green, lime, yellow, blue, cyan, orange."<br>`docs/For_Users/card.md#Text editor`: "View options: - Edit code (ctrl + 7) - Live code (ctrl + 8) - Preview code (ctrl + 9)"<br>`docs/For_Users/card.md#Card description`: "All modifications are done using toolbar. In order to format text, select it and apply one of the options. You can also click on them to use defaults. For example, clicking on `+ Add colored text` will create red text by default." |
