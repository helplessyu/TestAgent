# 重命名列表
by: case_designer, case_prospector
功能点编码: fu-list-rename

## 关联功能
- 编码: fu-list-rename
- 模块: For Users
- 依赖前置功能点: fc-board-view, fu-board-create, fu-list-create

## 前置条件
用户已登录，在看板视图中
用户已登录，当前处于某看板视图，看板中存在至少一个列表，且用户拥有编辑该看板的权限。

## 用例列表

### 通过列表菜单重命名 [正向]
步骤:
1. 在看板中，点击目标列表右上角的省略号（ellipsis）图标。
2. 在菜单中选择编辑/重命名选项。
3. 输入新的列表名称。
4. 确认保存。

预期:
1. 列表标题更新为新名称。
2. 看板上该列表立即显示新名称。

### 重命名后取消操作 [替代]
步骤:
1. 打开重命名输入框并修改名称。
2. 按 Esc 或点击取消。

预期:
1. 列表名称保持原样，未发生变化。

### 重命名为空名称 [边界]
步骤:
1. 在重命名输入框中删除全部内容。
2. 尝试确认保存。

预期:
1. 系统拒绝保存空名称，显示必填提示或恢复原名称。

### 重命名为超长名称 [边界]
步骤:
1. 输入超过 100 个字符的列表名称并保存。

预期:
1. 系统限制长度或正常保存，标题可能截断显示。

### 无权限用户尝试重命名 [负向]
步骤:
1. 以仅查看权限的用户身份尝试重命名列表。

预期:
1. 列表菜单中无重命名选项，或提示权限不足。

### 点击列表名称直接编辑 [正向]
步骤:
1. 在看板视图中，点击某个列表的标题名称
2. 名称变为可编辑输入框
3. 输入新名称
4. 按 Enter 或点击外部确认

预期:
1. 标题变为输入框
2. 新名称显示
3. 列表名称更新为输入的新名称

### 通过 Edit List 菜单重命名 [替代]
步骤:
1. 点击列表标题旁的 "Edit List" (ellipsis) 按钮
2. 在菜单中选择 "Rename List"
3. 输入新名称并确认

预期:
1. 菜单弹出
2. 进入编辑模式
3. 列表名称更新

### 超长名称 [边界]
步骤:
1. 输入超过 100 个字符的列表名称

预期:
1. 系统可能截断或限制输入长度

### 清空名称保存 [负向]
步骤:
1. 删除列表名称所有字符
2. 按 Enter 保存

预期:
1. 系统拒绝保存空名称，保持原名称或恢复默认值

## 来源依据
- `docs/For_Users/list.md#Creating, editing and deleting the list`: "You can edit the list name by clicking on the three dots in the top-right corner of a list."
- `依据通用经验`: 空值、超长输入、无权限。
- `docs/For_Users/list.md#Creating, editing and deleting the list`: "Click the list name to edit it, or use the Edit List menu"
- `依据通用经验`: 列表名称通常支持直接点击编辑

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 重命名列表_正向 | for_users | 用户已登录，在看板视图中 用户已登录，当前处于某看板视图，看板中存在至少一个列表，且用户拥有编辑该看板的权限。 | 1. 在看板中，点击目标列表右上角的省略号（ellipsis）图标。<br>2. 在菜单中选择编辑/重命名选项。<br>3. 输入新的列表名称。<br>4. 确认保存。<br>1. 打开重命名输入框并修改名称。<br>2. 按 Esc 或点击取消。<br>1. 在看板视图中，点击某个列表的标题名称<br>2. 名称变为可编辑输入框<br>3. 输入新名称<br>4. 按 Enter 或点击外部确认<br>1. 点击列表标题旁的 "Edit List" (ellipsis) 按钮<br>2. 在菜单中选择 "Rename List"<br>3. 输入新名称并确认 | 1. 列表标题更新为新名称。<br>2. 看板上该列表立即显示新名称。<br>1. 列表名称保持原样，未发生变化。<br>1. 标题变为输入框<br>2. 新名称显示<br>3. 列表名称更新为输入的新名称<br>1. 菜单弹出<br>2. 进入编辑模式<br>3. 列表名称更新 | `docs/For_Users/list.md#Creating, editing and deleting the list`: "You can edit the list name by clicking on the three dots in the top-right corner of a list."<br>`docs/For_Users/list.md#Creating, editing and deleting the list`: "Click the list name to edit it, or use the Edit List menu"<br>`依据通用经验`: 空值、超长输入、无权限。<br>`依据通用经验`: 列表名称通常支持直接点击编辑 |
| 重命名列表_反向 | for_users | 用户已登录，在看板视图中 用户已登录，当前处于某看板视图，看板中存在至少一个列表，且用户拥有编辑该看板的权限。 | 1. 在重命名输入框中删除全部内容。<br>2. 尝试确认保存。<br>1. 输入超过 100 个字符的列表名称并保存。<br>1. 以仅查看权限的用户身份尝试重命名列表。<br>1. 输入超过 100 个字符的列表名称<br>1. 删除列表名称所有字符<br>2. 按 Enter 保存 | 1. 系统拒绝保存空名称，显示必填提示或恢复原名称。<br>1. 系统限制长度或正常保存，标题可能截断显示。<br>1. 列表菜单中无重命名选项，或提示权限不足。<br>1. 系统可能截断或限制输入长度<br>1. 系统拒绝保存空名称，保持原名称或恢复默认值 | `docs/For_Users/list.md#Creating, editing and deleting the list`: "You can edit the list name by clicking on the three dots in the top-right corner of a list."<br>`docs/For_Users/list.md#Creating, editing and deleting the list`: "Click the list name to edit it, or use the Edit List menu"<br>`依据通用经验`: 空值、超长输入、无权限。<br>`依据通用经验`: 列表名称通常支持直接点击编辑 |
