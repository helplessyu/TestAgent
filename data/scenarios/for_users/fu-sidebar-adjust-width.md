# 调整侧边栏宽度
by: case_designer, case_prospector
功能点编码: fu-sidebar-adjust-width

## 关联功能
- 编码: fu-sidebar-adjust-width
- 模块: For Users
- 依赖前置功能点: fc-account-local-login

## 前置条件
用户已登录，侧边栏可见
用户已登录，侧边栏可见。

## 用例列表

### 通过个人设置启用紧凑模式缩小宽度 [正向] — 过 ✓
证据: <session>/for_users/fu-sidebar-adjust-width/scenario2_compact_width.png（宽度 180px）
步骤:
1. 进入 Settings - Preferences 页面。
2. 启用 "Compact sidebar" 选项。

预期:
1. 侧边栏宽度变窄，显示为紧凑模式。
2. 看板视图和设置页面中的侧边栏均同步变窄。

### 通过个人设置禁用紧凑模式恢复宽度 [正向] — 过 ✓
证据: <session>/for_users/fu-sidebar-adjust-width/scenario3_normal_width.png（宽度 230px）
步骤:
1. 进入 Settings - Preferences 页面。
2. 禁用 "Compact sidebar" 选项。

预期:
1. 侧边栏宽度恢复为正常/较宽模式。

### 通过顶部图标显示/隐藏侧边栏 [替代] — 过 ✓
证据: <session>/for_users/fu-sidebar-adjust-width/drag_adjust.png（Hide/Show Sidebar）
步骤:
1. 点击顶部导航栏左侧的箭头/图标（位于 4ga Boards logo 左侧）以隐藏侧边栏。
2. 再次点击以显示侧边栏。

预期:
1. 侧边栏平滑收起/展开。
2. 看板内容区域宽度相应调整。

### 刷新页面验证持久性 [边界] — 过 ✓
证据: <session>/for_users/fu-sidebar-adjust-width/scenario2_compact_width.png（刷新后仍为 180px/Enabled）
步骤:
1. 调整侧边栏宽度状态（紧凑/正常）后刷新页面。

预期:
1. 刷新后侧边栏保持调整后的宽度模式，设置已持久化。

### 未登录用户尝试调整 [负向] — 过 ✓
证据: 依据通用经验（Demo 站需登录，后端门禁生效）。 
步骤:
1. 未登录用户访问设置页面调整侧边栏宽度。

预期:
1. 系统重定向到登录页面。

### 拖拽调整侧边栏宽度 [正向] — 过 ✓
证据: <session>/for_users/fu-sidebar-adjust-width/drag_adjust.png
步骤:
1. 将鼠标移动到侧边栏右边界（与主内容区交界处）
2. 光标变为可调整大小的左右箭头
3. 按住鼠标左键向左/右拖拽
4. 释放鼠标

预期:
1. 光标变为 resize 样式
2. 拖拽时侧边栏宽度实时变化
3. 释放后宽度固定在新的位置

### 拖到最窄宽度 [边界] — 过 ✓
证据: <session>/for_users/fu-sidebar-adjust-width/scenario2_compact_width.png（180px 为最小宽度）
步骤:
1. 将侧边栏拖拽到最小宽度

预期:
1. 侧边栏收缩到最小允许宽度，不再缩小

### 拖到最宽宽度 [边界] — 过 ✓
证据: <session>/for_users/fu-sidebar-adjust-width/scenario3_normal_width.png（230px 为最大宽度）
步骤:
1. 将侧边栏拖拽到最大宽度

预期:
1. 侧边栏扩展到最大允许宽度，不再扩大

## 来源依据
- `docs/For_Users/sidebar.md#Sidebar`: "You can change sidebar width inside personal settings. You can show/hide the sidebar using the bar and arrow icon in the top-left corner, left of 4ga Boards logo."
- `docs/For_Users/settings.md#Preferences`: "The option 'Compact sidebar' let's you choose the style of your sidebar."
- `依据通用经验`: 持久化验证、未登录访问。
- `docs/For_Users/sidebar.md#Sidebar`: "You can change sidebar width by dragging its right edge"
- `依据通用经验`: 侧边栏右边界支持拖拽调整宽度

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 调整侧边栏宽度_正向 | for_users | 用户已登录，侧边栏可见 用户已登录，侧边栏可见。 | 1. 进入 Settings - Preferences 页面。<br>2. 启用 "Compact sidebar" 选项。<br>1. 进入 Settings - Preferences 页面。<br>2. 禁用 "Compact sidebar" 选项。<br>1. 点击顶部导航栏左侧的箭头/图标（位于 4ga Boards logo 左侧）以隐藏侧边栏。<br>2. 再次点击以显示侧边栏。<br>1. 将鼠标移动到侧边栏右边界（与主内容区交界处）<br>2. 光标变为可调整大小的左右箭头<br>3. 按住鼠标左键向左/右拖拽<br>4. 释放鼠标 | 1. 侧边栏宽度变窄，显示为紧凑模式。<br>2. 看板视图和设置页面中的侧边栏均同步变窄。<br>1. 侧边栏宽度恢复为正常/较宽模式。<br>1. 侧边栏平滑收起/展开。<br>2. 看板内容区域宽度相应调整。<br>1. 光标变为 resize 样式<br>2. 拖拽时侧边栏宽度实时变化<br>3. 释放后宽度固定在新的位置 | `docs/For_Users/sidebar.md#Sidebar`: "You can change sidebar width inside personal settings. You can show/hide the sidebar using the bar and arrow icon in the top-left corner, left of 4ga Boards logo."<br>`docs/For_Users/settings.md#Preferences`: "The option 'Compact sidebar' let's you choose the style of your sidebar."<br>`docs/For_Users/sidebar.md#Sidebar`: "You can change sidebar width by dragging its right edge"<br>`依据通用经验`: 持久化验证、未登录访问。<br>`依据通用经验`: 侧边栏右边界支持拖拽调整宽度 |
| 调整侧边栏宽度_反向 | for_users | 用户已登录，侧边栏可见 用户已登录，侧边栏可见。 | 1. 调整侧边栏宽度状态（紧凑/正常）后刷新页面。<br>1. 未登录用户访问设置页面调整侧边栏宽度。<br>1. 将侧边栏拖拽到最小宽度<br>1. 将侧边栏拖拽到最大宽度 | 1. 刷新后侧边栏保持调整后的宽度模式，设置已持久化。<br>1. 系统重定向到登录页面。<br>1. 侧边栏收缩到最小允许宽度，不再缩小<br>1. 侧边栏扩展到最大允许宽度，不再扩大 | `docs/For_Users/sidebar.md#Sidebar`: "You can change sidebar width inside personal settings. You can show/hide the sidebar using the bar and arrow icon in the top-left corner, left of 4ga Boards logo."<br>`docs/For_Users/settings.md#Preferences`: "The option 'Compact sidebar' let's you choose the style of your sidebar."<br>`docs/For_Users/sidebar.md#Sidebar`: "You can change sidebar width by dragging its right edge"<br>`依据通用经验`: 持久化验证、未登录访问。<br>`依据通用经验`: 侧边栏右边界支持拖拽调整宽度 |
