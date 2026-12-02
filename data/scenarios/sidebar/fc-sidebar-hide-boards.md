# 收起/展开项目内看板列表
by: case_designer, case_prospector
功能点编码: fc-sidebar-hide-boards

## 关联功能
- 编码: fc-sidebar-hide-boards
- 模块: 侧边栏导航
- 依赖前置功能点: 无

## 前置条件
- 当前项目下至少有一个看板
- 用户已登录
侧边栏中至少存在一个包含看板的项目

## 用例列表

### 点击三角按钮收起项目内看板列表 [正向]
步骤:
1. 在侧边栏中找到某个已展开的项目名称
2. 点击项目名称左侧的三角/箭头按钮

预期:
1. 项目名称左侧显示向下的三角（展开状态）
2. 三角方向变为向右（收起状态），该项目下的看板列表被隐藏

### 点击三角按钮展开项目内看板列表 [正向]
步骤:
1. 在侧边栏中找到某个已收起的项目名称
2. 点击项目名称左侧的向右三角按钮

预期:
1. 项目名称左侧显示向右的三角（收起状态）
2. 三角方向变为向下（展开状态），该项目下的看板列表重新显示

### 收起/展开状态在页面刷新后保持 [边界]
步骤:
1. 将某项目收起（点击三角按钮）
2. 刷新浏览器页面

预期:
1. 该项目处于收起状态
2. 页面刷新后，该项目仍保持收起状态（若系统有记忆功能），或恢复为默认展开状态

### 项目内无看板时三角按钮状态 [边界]
步骤:
1. 创建一个不含任何看板的项目
2. 查看侧边栏中该项目的三角按钮

预期:
1. 项目创建成功
2. 该项目名称左侧不显示三角按钮，或三角按钮处于禁用/灰色状态

### 收起项目内看板列表 [正向]
步骤:
1. 在 Dashboard 页面查看侧边栏
2. 确认目标项目下的看板列表处于展开状态
3. 点击项目旁的 "Hide boards" 按钮

预期:
1. 侧边栏正常显示
2. 看板列表可见
3. 按钮变为 "Show boards"，该项目下的看板列表收起隐藏

### 展开项目内看板列表 [正向]
步骤:
1. 确认目标项目下的看板列表处于收起状态
2. 点击项目旁的 "Show boards" 按钮

预期:
1. 看板列表不可见
2. 按钮变为 "Hide boards"，该项目下的看板列表展开显示

### 收起状态下刷新页面 [边界]
步骤:
1. 收起项目内看板列表
2. 刷新页面

预期:
1. 列表收起
2. 页面重新加载后，该项目看板列表仍保持收起状态

### 多个项目分别控制 [正向]
步骤:
1. 收起项目 A 的看板列表
2. 展开项目 B 的看板列表

预期:
1. 项目 A 看板列表收起
2. 项目 B 看板列表展开，两个项目的收起/展开状态互不影响

## 来源依据
- `docs/For_Users/sidebar.md#triangle button`: "You can show/hide the boards in projects using triangle button on the left of the project name. It will show all of the boards within this project that you have access to (unless there is an active filtering hiding some of them)."
- `依据通用经验`: 无看板的空状态/刷新后状态保持为通用边界场景
- `依据实测观察`: 实测观察到点击 "Hide boards" 后按钮变为 "Show boards"，并通过 WebSocket PATCH 请求将 isCollapsed 更新为 true；再次点击后 isCollapsed 更新为 false
- `依据通用经验`: 状态持久化、多项目独立控制

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 收起/展开项目内看板列表_正向 | sidebar | - 当前项目下至少有一个看板 - 用户已登录 侧边栏中至少存在一个包含看板的项目 | 1. 在侧边栏中找到某个已展开的项目名称<br>2. 点击项目名称左侧的三角/箭头按钮<br>1. 在侧边栏中找到某个已收起的项目名称<br>2. 点击项目名称左侧的向右三角按钮<br>1. 在 Dashboard 页面查看侧边栏<br>2. 确认目标项目下的看板列表处于展开状态<br>3. 点击项目旁的 "Hide boards" 按钮<br>1. 确认目标项目下的看板列表处于收起状态<br>2. 点击项目旁的 "Show boards" 按钮<br>1. 收起项目 A 的看板列表<br>2. 展开项目 B 的看板列表 | 1. 项目名称左侧显示向下的三角（展开状态）<br>2. 三角方向变为向右（收起状态），该项目下的看板列表被隐藏<br>1. 项目名称左侧显示向右的三角（收起状态）<br>2. 三角方向变为向下（展开状态），该项目下的看板列表重新显示<br>1. 侧边栏正常显示<br>2. 看板列表可见<br>3. 按钮变为 "Show boards"，该项目下的看板列表收起隐藏<br>1. 看板列表不可见<br>2. 按钮变为 "Hide boards"，该项目下的看板列表展开显示<br>1. 项目 A 看板列表收起<br>2. 项目 B 看板列表展开，两个项目的收起/展开状态互不影响 | `docs/For_Users/sidebar.md#triangle button`: "You can show/hide the boards in projects using triangle button on the left of the project name. It will show all of the boards within this project that you have access to (unless there is an active filtering hiding some of them)."<br>`依据通用经验`: 无看板的空状态/刷新后状态保持为通用边界场景<br>`依据通用经验`: 状态持久化、多项目独立控制 |
| 收起/展开项目内看板列表_反向 | sidebar | - 当前项目下至少有一个看板 - 用户已登录 侧边栏中至少存在一个包含看板的项目 | 1. 将某项目收起（点击三角按钮）<br>2. 刷新浏览器页面<br>1. 创建一个不含任何看板的项目<br>2. 查看侧边栏中该项目的三角按钮<br>1. 收起项目内看板列表<br>2. 刷新页面 | 1. 该项目处于收起状态<br>2. 页面刷新后，该项目仍保持收起状态（若系统有记忆功能），或恢复为默认展开状态<br>1. 项目创建成功<br>2. 该项目名称左侧不显示三角按钮，或三角按钮处于禁用/灰色状态<br>1. 列表收起<br>2. 页面重新加载后，该项目看板列表仍保持收起状态 | `docs/For_Users/sidebar.md#triangle button`: "You can show/hide the boards in projects using triangle button on the left of the project name. It will show all of the boards within this project that you have access to (unless there is an active filtering hiding some of them)."<br>`依据通用经验`: 无看板的空状态/刷新后状态保持为通用边界场景<br>`依据通用经验`: 状态持久化、多项目独立控制 |
