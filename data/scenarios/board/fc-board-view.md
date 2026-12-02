# 查看看板主界面
by: case_designer, case_prospector
功能点编码: fc-board-view

## 关联功能
- 编码: fc-board-view
- 模块: board
- 依赖前置功能点: fc-account-local-login / fc-account-sso-github / fc-account-sso-microsoft / fc-sidebar-nav-board

## 前置条件
用户已成功登录系统，且至少有一个可访问的看板。
用户已登录系统，且属于至少一个项目，该项目下存在至少一个看板。

## 用例列表

### 通过侧边栏进入看板 [正向]
步骤:
1. 在左侧边栏定位目标项目，展开其下的看板列表
2. 点击目标看板名称
3. 等待主区域加载完成

预期:
1. 主区域切换为该看板的主界面
2. 看板内各列表及卡片正确渲染
3. 侧边栏中当前看板处于高亮/选中状态

### 通过 URL 直接进入看板 [替代]
步骤:
1. 在浏览器地址栏输入看板直接链接（如 /boards/:id）
2. 回车访问

预期:
1. 页面加载并直接进入该看板主界面
2. 侧边栏同步展开并高亮对应看板

### 进入空看板 [边界]
步骤:
1. 点击进入一个没有任何列表和卡片的新建看板

预期:
1. 看板主区域显示空状态提示（如 guiding tips 或 “+ Add List” 入口）
2. 侧边栏高亮该看板

### 未登录用户访问看板 [负向]
步骤:
1. 在未登录状态下直接访问看板 URL

预期:
1. 页面被重定向至登录页面 /login
2. 不暴露看板内部数据

### 访问无权限的看板 [负向]
步骤:
1. 登录后尝试访问不属于当前用户、也无共享权限的看板 URL

预期:
1. 页面显示 403 禁止访问提示，或重定向至默认首页
2. 不渲染该看板内容

### 通过侧边栏进入看板 [正向] （来自 case_prospector）
步骤:
1. 登录系统后进入 Dashboard 页面
2. 在左侧侧边栏中点击目标看板名称（如 "Learn 4ga Boards"）

预期:
1. 页面导航到看板主界面
2. 显示看板标题、卡片数量、成员信息
3. 显示所有列表和卡片
4. 顶部工具栏显示过滤、视图切换等操作按钮

### 通过直接 URL 访问看板 [替代]
步骤:
1. 在浏览器地址栏输入看板的直接 URL（如 https://demo.4gaboards.com/boards/<board_id>）
2. 按回车键访问

预期:
1. 页面加载并显示看板主界面
2. 看板数据正确加载
3. 用户具有访问权限时正常显示，无权限时显示错误提示

### 查看包含多个列表和卡片的看板 [边界]
步骤:
1. 进入一个包含多个列表（如 Getting Started、Useful Links、Basics 等）和大量卡片的看板
2. 滚动浏览所有列表

预期:
1. 看板主界面正确加载所有列表
2. 每个列表显示正确的卡片数量
3. 页面滚动流畅，列表和卡片渲染正确

### 查看空看板 [边界]
步骤:
1. 创建一个没有任何列表和卡片的新看板
2. 进入该看板

预期:
1. 看板主界面显示为空
2. 显示 "Add List" 按钮
3. 页面不出现错误或异常

### 访问不存在的看板 [负向]
步骤:
1. 在浏览器地址栏输入一个不存在的看板 ID
2. 按回车键访问

预期:
1. 页面显示 404 错误或不存在的提示
2. 不泄露其他看板信息
3. 提供返回 Dashboard 或看板列表的链接

### 访问无权限的看板 [负向] （来自 case_prospector）
步骤:
1. 尝试访问一个用户没有被授权访问的看板
2. 在浏览器地址栏输入该看板的 URL

预期:
1. 页面显示权限不足或访问被拒绝的提示
2. 不显示看板的任何内容
3. 提供返回 Dashboard 的链接

## 来源依据
- `docs/For_Users/board.md#Board`: Board view is the main view of this app - you will spend here most of your time.
- `docs/For_Users/board.md#Board permissions`: Each member of the board can have different permission.
- `依据通用经验`: 未登录与越权访问场景
- `依据实测观察`: 实测观察到通过侧边栏点击看板名称后，页面导航到看板主界面，显示看板标题 "Learn 4ga Boards"、卡片数量 "31 cards"、成员信息、所有列表和卡片，以及顶部过滤、视图切换等操作按钮。

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 查看看板主界面_正向 | board | 用户已成功登录系统，且至少有一个可访问的看板。 用户已登录系统，且属于至少一个项目，该项目下存在至少一个看板。 | 1. 在左侧边栏定位目标项目，展开其下的看板列表<br>2. 点击目标看板名称<br>3. 等待主区域加载完成<br>1. 在浏览器地址栏输入看板直接链接（如 /boards/:id）<br>2. 回车访问<br>1. 登录系统后进入 Dashboard 页面<br>2. 在左侧侧边栏中点击目标看板名称（如 "Learn 4ga Boards"）<br>1. 在浏览器地址栏输入看板的直接 URL（如 https://demo.4gaboards.com/boards/＜board_id＞）<br>2. 按回车键访问 | 1. 主区域切换为该看板的主界面<br>2. 看板内各列表及卡片正确渲染<br>3. 侧边栏中当前看板处于高亮/选中状态<br>1. 页面加载并直接进入该看板主界面<br>2. 侧边栏同步展开并高亮对应看板<br>1. 页面导航到看板主界面<br>2. 显示看板标题、卡片数量、成员信息<br>3. 显示所有列表和卡片<br>4. 顶部工具栏显示过滤、视图切换等操作按钮<br>1. 页面加载并显示看板主界面<br>2. 看板数据正确加载<br>3. 用户具有访问权限时正常显示，无权限时显示错误提示 | `docs/For_Users/board.md#Board`: Board view is the main view of this app - you will spend here most of your time.<br>`docs/For_Users/board.md#Board permissions`: Each member of the board can have different permission.<br>`依据通用经验`: 未登录与越权访问场景 |
| 查看看板主界面_反向 | board | 用户已成功登录系统，且至少有一个可访问的看板。 用户已登录系统，且属于至少一个项目，该项目下存在至少一个看板。 | 1. 点击进入一个没有任何列表和卡片的新建看板<br>1. 在未登录状态下直接访问看板 URL<br>1. 登录后尝试访问不属于当前用户、也无共享权限的看板 URL<br>1. 进入一个包含多个列表（如 Getting Started、Useful Links、Basics 等）和大量卡片的看板<br>2. 滚动浏览所有列表<br>1. 创建一个没有任何列表和卡片的新看板<br>2. 进入该看板<br>1. 在浏览器地址栏输入一个不存在的看板 ID<br>2. 按回车键访问<br>1. 尝试访问一个用户没有被授权访问的看板<br>2. 在浏览器地址栏输入该看板的 URL | 1. 看板主区域显示空状态提示（如 guiding tips 或 “+ Add List” 入口）<br>2. 侧边栏高亮该看板<br>1. 页面被重定向至登录页面 /login<br>2. 不暴露看板内部数据<br>1. 页面显示 403 禁止访问提示，或重定向至默认首页<br>2. 不渲染该看板内容<br>1. 看板主界面正确加载所有列表<br>2. 每个列表显示正确的卡片数量<br>3. 页面滚动流畅，列表和卡片渲染正确<br>1. 看板主界面显示为空<br>2. 显示 "Add List" 按钮<br>3. 页面不出现错误或异常<br>1. 页面显示 404 错误或不存在的提示<br>2. 不泄露其他看板信息<br>3. 提供返回 Dashboard 或看板列表的链接<br>1. 页面显示权限不足或访问被拒绝的提示<br>2. 不显示看板的任何内容<br>3. 提供返回 Dashboard 的链接 | `docs/For_Users/board.md#Board`: Board view is the main view of this app - you will spend here most of your time.<br>`docs/For_Users/board.md#Board permissions`: Each member of the board can have different permission.<br>`依据通用经验`: 未登录与越权访问场景 |
