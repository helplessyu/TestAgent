# 显示/隐藏侧边栏
by: case_designer, case_prospector
功能点编码: fu-sidebar-toggle

## 关联功能
- 编码: fu-sidebar-toggle
- 模块: For Users
- 依赖前置功能点: fc-account-local-login

## 前置条件
用户已登录
用户已登录，侧边栏当前处于可见状态。

## 用例列表

### 隐藏侧边栏 [正向]
步骤:
1. 在看板视图或 Dashboard 中，点击顶部导航栏左侧的箭头/图标（位于 4ga Boards logo 左侧）。

预期:
1. 侧边栏平滑收起，消失在屏幕左侧。
2. 看板内容区域或 Dashboard 区域宽度扩展，占据原侧边栏空间。

### 显示侧边栏 [正向]
步骤:
1. 在侧边栏已隐藏的状态下，再次点击顶部左侧的箭头/图标。

预期:
1. 侧边栏平滑展开，重新显示在屏幕左侧。
2. 内容区域宽度相应收缩。

### 刷新页面验证持久性 [边界]
步骤:
1. 隐藏侧边栏后刷新浏览器页面。

预期:
1. 刷新后侧边栏保持隐藏状态，设置已持久化。

### 未登录用户查看侧边栏状态 [负向]
步骤:
1. 未登录用户访问首页。

预期:
1. 侧边栏不显示，或显示为未登录的简化状态，且顶部无显示/隐藏控制按钮。

### 点击 Hide Sidebar 隐藏 [正向]
步骤:
1. 在页面顶部找到 "Hide Sidebar" 按钮（或侧边栏左上角的箭头图标）
2. 点击按钮

预期:
1. 侧边栏向左滑出/收缩隐藏
2. 按钮变为 "Show Sidebar" 或箭头方向改变
3. 主内容区宽度扩展填满空间

### 点击 Show Sidebar 显示 [替代]
步骤:
1. 在侧边栏隐藏状态下，点击 "Show Sidebar" 按钮

预期:
1. 侧边栏滑入/展开显示
2. 按钮恢复为 "Hide Sidebar"
3. 主内容区宽度相应缩小

### 在紧凑模式下切换 [边界]
步骤:
1. 先启用 Compact Sidebar 设置
2. 尝试隐藏/显示侧边栏

预期:
1. 侧边栏正常隐藏和显示，展开时保持紧凑宽度

## 来源依据
- `docs/For_Users/sidebar.md#Sidebar`: "You can show/hide the sidebar using the bar and arrow icon in the top-left corner, left of 4ga Boards logo."
- `依据通用经验`: 持久化验证、未登录状态。
- `docs/For_Users/sidebar.md#Sidebar`: "Click the bar and arrow icon in the top-left corner to show or hide the sidebar"
- `依据实测观察`: 顶部有 Hide Sidebar 按钮，隐藏后可在左上角显示 Show Sidebar 按钮

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 显示/隐藏侧边栏_正向 | for_users | 用户已登录 用户已登录，侧边栏当前处于可见状态。 | 1. 在看板视图或 Dashboard 中，点击顶部导航栏左侧的箭头/图标（位于 4ga Boards logo 左侧）。<br>1. 在侧边栏已隐藏的状态下，再次点击顶部左侧的箭头/图标。<br>1. 在页面顶部找到 "Hide Sidebar" 按钮（或侧边栏左上角的箭头图标）<br>2. 点击按钮<br>1. 在侧边栏隐藏状态下，点击 "Show Sidebar" 按钮 | 1. 侧边栏平滑收起，消失在屏幕左侧。<br>2. 看板内容区域或 Dashboard 区域宽度扩展，占据原侧边栏空间。<br>1. 侧边栏平滑展开，重新显示在屏幕左侧。<br>2. 内容区域宽度相应收缩。<br>1. 侧边栏向左滑出/收缩隐藏<br>2. 按钮变为 "Show Sidebar" 或箭头方向改变<br>3. 主内容区宽度扩展填满空间<br>1. 侧边栏滑入/展开显示<br>2. 按钮恢复为 "Hide Sidebar"<br>3. 主内容区宽度相应缩小 | `docs/For_Users/sidebar.md#Sidebar`: "You can show/hide the sidebar using the bar and arrow icon in the top-left corner, left of 4ga Boards logo."<br>`docs/For_Users/sidebar.md#Sidebar`: "Click the bar and arrow icon in the top-left corner to show or hide the sidebar"<br>`依据通用经验`: 持久化验证、未登录状态。 |
| 显示/隐藏侧边栏_反向 | for_users | 用户已登录 用户已登录，侧边栏当前处于可见状态。 | 1. 隐藏侧边栏后刷新浏览器页面。<br>1. 未登录用户访问首页。<br>1. 先启用 Compact Sidebar 设置<br>2. 尝试隐藏/显示侧边栏 | 1. 刷新后侧边栏保持隐藏状态，设置已持久化。<br>1. 侧边栏不显示，或显示为未登录的简化状态，且顶部无显示/隐藏控制按钮。<br>1. 侧边栏正常隐藏和显示，展开时保持紧凑宽度 | `docs/For_Users/sidebar.md#Sidebar`: "You can show/hide the sidebar using the bar and arrow icon in the top-left corner, left of 4ga Boards logo."<br>`docs/For_Users/sidebar.md#Sidebar`: "Click the bar and arrow icon in the top-left corner to show or hide the sidebar"<br>`依据通用经验`: 持久化验证、未登录状态。 |
