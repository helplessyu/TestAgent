# 在侧边栏创建新看板
by: case_designer, case_prospector
功能点编码: fu-sidebar-add-board

## 关联功能
- 编码: fu-sidebar-add-board
- 模块: For Users
- 依赖前置功能点: fc-account-local-login

## 前置条件
用户已登录，侧边栏可见
用户已登录，侧边栏可见，且用户具备在目标项目中创建看板的权限。

## 用例列表

### 在侧边栏底部创建新看板 [正向]
步骤:
1. 在侧边栏中，点击底部的 "+ Add board" 按钮。
2. 输入看板名称。
3. 确认创建。

预期:
1. 新看板在对应项目下创建成功。
2. 侧边栏中该项目下出现新看板名称。
3. 页面自动跳转到新看板视图。

### 在项目已展开状态下创建 [替代]
步骤:
1. 先在侧边栏展开目标项目。
2. 点击 "+ Add board" 并创建。

预期:
1. 新看板出现在展开的项目列表中。

### 无权限时按钮不可见 [负向]
步骤:
1. 以无创建看板权限的用户身份查看侧边栏。

预期:
1. "+ Add board" 按钮不显示在侧边栏底部。

### 创建时输入空名称 [边界]
步骤:
1. 点击 "+ Add board" 后不输入名称直接确认。

预期:
1. 系统拒绝创建，提示看板名称必填。

### 点击 Add Board 创建看板 [正向]
步骤:
1. 在侧边栏中，找到并点击 "Add Board" 按钮
2. 在弹出的输入框中选择项目（如需要）并输入看板名称
3. 确认创建

预期:
1. 看板名称输入框出现
2. 新看板出现在对应项目下的侧边栏中
3. 可能自动导航到新看板

### 添加空名称看板 [负向]
步骤:
1. 点击 Add Board 后不输入名称直接确认

预期:
1. 系统拒绝创建空名称看板

## 来源依据
- `docs/For_Users/sidebar.md#Sidebar`: "If you have appriopriate permissions, the buttons `+ Add project` and `+ Add board` will be visible at the bottom of the sidebar."
- `依据通用经验`: 空名称校验、无权限保护。
- `docs/For_Users/sidebar.md#Sidebar`: "You can add a new board using the Add Board button in the sidebar"
- `依据实测观察`: 侧边栏中有 Add Board 按钮

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 在侧边栏创建新看板_正向 | for_users | 用户已登录，侧边栏可见 用户已登录，侧边栏可见，且用户具备在目标项目中创建看板的权限。 | 1. 在侧边栏中，点击底部的 "+ Add board" 按钮。<br>2. 输入看板名称。<br>3. 确认创建。<br>1. 先在侧边栏展开目标项目。<br>2. 点击 "+ Add board" 并创建。<br>1. 在侧边栏中，找到并点击 "Add Board" 按钮<br>2. 在弹出的输入框中选择项目（如需要）并输入看板名称<br>3. 确认创建 | 1. 新看板在对应项目下创建成功。<br>2. 侧边栏中该项目下出现新看板名称。<br>3. 页面自动跳转到新看板视图。<br>1. 新看板出现在展开的项目列表中。<br>1. 看板名称输入框出现<br>2. 新看板出现在对应项目下的侧边栏中<br>3. 可能自动导航到新看板 | `docs/For_Users/sidebar.md#Sidebar`: "If you have appriopriate permissions, the buttons `+ Add project` and `+ Add board` will be visible at the bottom of the sidebar."<br>`docs/For_Users/sidebar.md#Sidebar`: "You can add a new board using the Add Board button in the sidebar"<br>`依据通用经验`: 空名称校验、无权限保护。 |
| 在侧边栏创建新看板_反向 | for_users | 用户已登录，侧边栏可见 用户已登录，侧边栏可见，且用户具备在目标项目中创建看板的权限。 | 1. 以无创建看板权限的用户身份查看侧边栏。<br>1. 点击 "+ Add board" 后不输入名称直接确认。<br>1. 点击 Add Board 后不输入名称直接确认 | 1. "+ Add board" 按钮不显示在侧边栏底部。<br>1. 系统拒绝创建，提示看板名称必填。<br>1. 系统拒绝创建空名称看板 | `docs/For_Users/sidebar.md#Sidebar`: "If you have appriopriate permissions, the buttons `+ Add project` and `+ Add board` will be visible at the bottom of the sidebar."<br>`docs/For_Users/sidebar.md#Sidebar`: "You can add a new board using the Add Board button in the sidebar"<br>`依据通用经验`: 空名称校验、无权限保护。 |
