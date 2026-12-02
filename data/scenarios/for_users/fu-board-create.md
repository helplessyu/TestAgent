# 创建新看板
by: case_designer, case_prospector
功能点编码: fu-board-create

## 关联功能
- 编码: fu-board-create
- 模块: For Users
- 依赖前置功能点: fc-account-local-login, fu-project-create

## 前置条件
用户已登录且已创建/加入至少一个项目，当前用户具有管理员权限或项目创建权限。
用户已登录，已加入项目

## 用例列表

### 仅填写必填项创建看板 [正向]
步骤:
1. 点击屏幕右上角或侧栏底部的 "+Add Board" 按钮。
2. 在弹出窗口的看板名称输入框中填写看板名称（如 "Test Board"）。
3. 点击创建/确认按钮。

预期:
1. 弹出创建看板窗口，包含名称输入框、模板选择、导入选项。
2. 输入框接受合法看板名称。
3. 新看板在当前项目中创建成功，自动切换到该看板视图，侧栏同步显示新看板。

### 从侧边栏指定项目创建看板 [替代]
步骤:
1. 点击侧边栏底部的 "+Add Board" 按钮。
2. 在窗口中从下拉列表选择目标项目。
3. 填写名称并确认。

预期:
1. 弹出窗口包含项目选择下拉框。
2. 所选项目为将要创建看板的目标项目。
3. 看板在选定项目中创建，侧栏对应项目下新增看板。

### 从项目三点菜单创建看板 [替代]
步骤:
1. 在侧栏悬停项目名称，点击三点菜单。
2. 选择添加看板选项。
3. 填写名称并确认。

预期:
1. 三点菜单弹出包含添加看板条目。
2. 看板直接在该项目下创建。
3. 侧栏该项目下立即显示新看板。

### 看板名称为空 [边界]
步骤:
1. 点击 "+Add Board"。
2. 不填写名称直接点击创建。

预期:
1. 创建按钮呈禁用状态，或点击后提示 "Board name is required" 等必填校验信息。
2. 未创建任何看板。

### 看板名称超限 [边界]
步骤:
1. 点击 "+Add Board"。
2. 输入超长名称（如 255 个以上字符）。
3. 点击创建。

预期:
1. 输入框限制最大长度，或提交后提示名称过长。
2. 看板未创建或名称被截断保存（需确认实际行为）。

### 无权限用户尝试创建看板 [负向]
步骤:
1. 以无管理员权限的用户登录。
2. 查看侧栏和看板视图。

预期:
1. "+Add Board" 按钮不可见或禁用。
2. 项目三点菜单中无添加看板选项。

### 通过侧边栏按钮创建 [正向]
步骤:
1. 在左侧项目边栏点击 "Create new board" 按钮
2. 在弹出的对话框中输入看板名称
3. 点击 "Create" 确认

预期:
1. 侧边栏出现新建看板的输入框/对话框
2. 输入名称后按钮可点击
3. 新看板创建成功，自动跳转或出现在列表中

### 通过项目菜单创建 [替代]
步骤:
1. 在项目边栏点击项目名称旁的菜单
2. 选择创建看板选项
3. 输入看板名称并确认

预期:
1. 菜单展开并显示创建看板选项
2. 按提示完成创建

### 创建无名称看板 [边界]
步骤:
1. 打开创建看板对话框
2. 不输入名称直接点击创建

预期:
1. 输入框提示必填或创建按钮置灰不可点击
2. 系统阻止空名称创建

### 创建超长名称看板 [边界]
步骤:
1. 在名称框输入超过系统限制长度的字符（如100+字符）
2. 尝试创建

预期:
1. 输入框限制最大长度，或提交后提示名称过长
2. 无法创建超长名称看板

### 创建同名看板 [负向]
步骤:
1. 在项目下创建一个名为 "TestBoard" 的看板
2. 再次尝试创建同名看板

预期:
1. 第二次创建时提示看板名称已存在
2. 或允许同名但系统内部做区分（依实现而定，需确认）

## 来源依据
- `docs/For_Users/board.md#Creating a new board`: "simply click the `+Add Board` button that is located at the top-right corner of the screen to create new one inside the currently opened project. Alternatively you can add board using three-dot sidebar menu of a project"
- `docs/For_Users/board.md#Creating a new board`: "click the `+Add Board` button at the bottom of the sidebar. This will enable additional setting - choosing the project in which the board will be created from the dropdown list."
- `docs/For_Users/board.md#Creating a new board`: "This will open up a pop-up window in which you can name your board"
- `docs/For_Users/project.md#Project`: "If you don't see the option to create project it means you lack the administrator rights."
- `docs/For_Users/board.md#Creating a Board`: Creating a Board
- `依据实测观察`: 左侧项目边栏有 "Create new board" 按钮，点击后弹出创建对话框

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 创建新看板_正向 | for_users | 用户已登录且已创建/加入至少一个项目，当前用户具有管理员权限或项目创建权限。 用户已登录，已加入项目 | 1. 点击屏幕右上角或侧栏底部的 "+Add Board" 按钮。<br>2. 在弹出窗口的看板名称输入框中填写看板名称（如 "Test Board"）。<br>3. 点击创建/确认按钮。<br>1. 点击侧边栏底部的 "+Add Board" 按钮。<br>2. 在窗口中从下拉列表选择目标项目。<br>3. 填写名称并确认。<br>1. 在侧栏悬停项目名称，点击三点菜单。<br>2. 选择添加看板选项。<br>3. 填写名称并确认。<br>1. 在左侧项目边栏点击 "Create new board" 按钮<br>2. 在弹出的对话框中输入看板名称<br>3. 点击 "Create" 确认<br>1. 在项目边栏点击项目名称旁的菜单<br>2. 选择创建看板选项<br>3. 输入看板名称并确认 | 1. 弹出创建看板窗口，包含名称输入框、模板选择、导入选项。<br>2. 输入框接受合法看板名称。<br>3. 新看板在当前项目中创建成功，自动切换到该看板视图，侧栏同步显示新看板。<br>1. 弹出窗口包含项目选择下拉框。<br>2. 所选项目为将要创建看板的目标项目。<br>3. 看板在选定项目中创建，侧栏对应项目下新增看板。<br>1. 三点菜单弹出包含添加看板条目。<br>2. 看板直接在该项目下创建。<br>3. 侧栏该项目下立即显示新看板。<br>1. 侧边栏出现新建看板的输入框/对话框<br>2. 输入名称后按钮可点击<br>3. 新看板创建成功，自动跳转或出现在列表中<br>1. 菜单展开并显示创建看板选项<br>2. 按提示完成创建 | `docs/For_Users/board.md#Creating a new board`: "simply click the `+Add Board` button that is located at the top-right corner of the screen to create new one inside the currently opened project. Alternatively you can add board using three-dot sidebar menu of a project"<br>`docs/For_Users/board.md#Creating a new board`: "click the `+Add Board` button at the bottom of the sidebar. This will enable additional setting - choosing the project in which the board will be created from the dropdown list."<br>`docs/For_Users/board.md#Creating a new board`: "This will open up a pop-up window in which you can name your board"<br>`docs/For_Users/project.md#Project`: "If you don't see the option to create project it means you lack the administrator rights."<br>`docs/For_Users/board.md#Creating a Board`: Creating a Board |
| 创建新看板_反向 | for_users | 用户已登录且已创建/加入至少一个项目，当前用户具有管理员权限或项目创建权限。 用户已登录，已加入项目 | 1. 点击 "+Add Board"。<br>2. 不填写名称直接点击创建。<br>1. 点击 "+Add Board"。<br>2. 输入超长名称（如 255 个以上字符）。<br>3. 点击创建。<br>1. 以无管理员权限的用户登录。<br>2. 查看侧栏和看板视图。<br>1. 打开创建看板对话框<br>2. 不输入名称直接点击创建<br>1. 在名称框输入超过系统限制长度的字符（如100+字符）<br>2. 尝试创建<br>1. 在项目下创建一个名为 "TestBoard" 的看板<br>2. 再次尝试创建同名看板 | 1. 创建按钮呈禁用状态，或点击后提示 "Board name is required" 等必填校验信息。<br>2. 未创建任何看板。<br>1. 输入框限制最大长度，或提交后提示名称过长。<br>2. 看板未创建或名称被截断保存（需确认实际行为）。<br>1. "+Add Board" 按钮不可见或禁用。<br>2. 项目三点菜单中无添加看板选项。<br>1. 输入框提示必填或创建按钮置灰不可点击<br>2. 系统阻止空名称创建<br>1. 输入框限制最大长度，或提交后提示名称过长<br>2. 无法创建超长名称看板<br>1. 第二次创建时提示看板名称已存在<br>2. 或允许同名但系统内部做区分（依实现而定，需确认） | `docs/For_Users/board.md#Creating a new board`: "simply click the `+Add Board` button that is located at the top-right corner of the screen to create new one inside the currently opened project. Alternatively you can add board using three-dot sidebar menu of a project"<br>`docs/For_Users/board.md#Creating a new board`: "click the `+Add Board` button at the bottom of the sidebar. This will enable additional setting - choosing the project in which the board will be created from the dropdown list."<br>`docs/For_Users/board.md#Creating a new board`: "This will open up a pop-up window in which you can name your board"<br>`docs/For_Users/project.md#Project`: "If you don't see the option to create project it means you lack the administrator rights."<br>`docs/For_Users/board.md#Creating a Board`: Creating a Board |
