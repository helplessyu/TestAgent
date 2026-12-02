# 启用/禁用紧凑侧边栏
by: case_designer, case_prospector
功能点编码: fu-settings-compact-sidebar

## 关联功能
- 编码: fu-settings-compact-sidebar
- 模块: For Users
- 依赖前置功能点: fc-account-local-login

## 前置条件
用户已登录，且当前处于 Settings 页面的 Preferences 板块。
用户已登录，位于 Settings > Preferences 页面

## 用例列表

### 启用紧凑侧边栏 [正向]
步骤:
1. 在 Preferences 页面中，找到 "Compact sidebar" 选项。
2. 将该开关切换为启用/ON 状态。
3. 观察侧边栏变化。

预期:
1. 设置保存后（或实时生效），侧边栏宽度变窄。
2. 看板视图中列表区域获得更多水平空间。
3. 侧边栏中的文字/图标可能简化为仅图标或缩略显示。

### 禁用紧凑侧边栏 [正向]
步骤:
1. 将 "Compact sidebar" 开关切换为禁用/OFF 状态。

预期:
1. 侧边栏恢复为较宽的普通模式。
2. 长项目名称可以完整显示。

### 切换后刷新页面验证持久性 [边界]
步骤:
1. 启用紧凑侧边栏后刷新浏览器页面。

预期:
1. 刷新后侧边栏仍保持紧凑模式，设置已持久化。

### 未登录用户尝试修改 [负向]
步骤:
1. 未登录用户直接访问 /settings/preferences 并切换开关。

预期:
1. 系统重定向到登录页面。

### 切换 Compact Sidebar 开关 [正向]
步骤:
1. 在 Preferences 页面找到 "Compact Sidebar" 行
2. 点击该行中的开关按钮
3. 观察侧边栏宽度变化

预期:
1. 开关状态切换（Disabled -> Enabled 或反之）
2. 侧边栏立即变窄（紧凑模式）或恢复默认宽度
3. 设置自动保存（或需手动保存）

### 立即生效验证 [边界]
步骤:
1. 启用 Compact Sidebar
2. 切换到看板视图观察侧边栏

预期:
1. 侧边栏在看板视图中也保持紧凑宽度

## 来源依据
- `docs/For_Users/settings.md#Preferences`: "The option 'Compact sidebar' let's you choose the style of your sidebar (applicable for both settings and board sidebars). If you enable it, you sidebar will be slim. This option is great if you prefer minimalistic design and more room for your lists in the board view. If you disable it, the sidebar will be bulkier, which might be useful if you have long project names."
- `依据通用经验`: 持久化验证、未登录访问。
- `docs/For_Users/settings.md#Preferences`: "Toggle the Compact Sidebar option to make the sidebar narrower"
- `依据实测观察`: Preferences 表格中 Compact Sidebar 行有开关按钮，描述为 "This option makes the sidebar narrower."

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 启用/禁用紧凑侧边栏_正向 | for_users | 用户已登录，且当前处于 Settings 页面的 Preferences 板块。 用户已登录，位于 Settings ＞ Preferences 页面 | 1. 在 Preferences 页面中，找到 "Compact sidebar" 选项。<br>2. 将该开关切换为启用/ON 状态。<br>3. 观察侧边栏变化。<br>1. 将 "Compact sidebar" 开关切换为禁用/OFF 状态。<br>1. 在 Preferences 页面找到 "Compact Sidebar" 行<br>2. 点击该行中的开关按钮<br>3. 观察侧边栏宽度变化 | 1. 设置保存后（或实时生效），侧边栏宽度变窄。<br>2. 看板视图中列表区域获得更多水平空间。<br>3. 侧边栏中的文字/图标可能简化为仅图标或缩略显示。<br>1. 侧边栏恢复为较宽的普通模式。<br>2. 长项目名称可以完整显示。<br>1. 开关状态切换（Disabled -＞ Enabled 或反之）<br>2. 侧边栏立即变窄（紧凑模式）或恢复默认宽度<br>3. 设置自动保存（或需手动保存） | `docs/For_Users/settings.md#Preferences`: "The option 'Compact sidebar' let's you choose the style of your sidebar (applicable for both settings and board sidebars). If you enable it, you sidebar will be slim. This option is great if you prefer minimalistic design and more room for your lists in the board view. If you disable it, the sidebar will be bulkier, which might be useful if you have long project names."<br>`docs/For_Users/settings.md#Preferences`: "Toggle the Compact Sidebar option to make the sidebar narrower"<br>`依据通用经验`: 持久化验证、未登录访问。 |
| 启用/禁用紧凑侧边栏_反向 | for_users | 用户已登录，且当前处于 Settings 页面的 Preferences 板块。 用户已登录，位于 Settings ＞ Preferences 页面 | 1. 启用紧凑侧边栏后刷新浏览器页面。<br>1. 未登录用户直接访问 /settings/preferences 并切换开关。<br>1. 启用 Compact Sidebar<br>2. 切换到看板视图观察侧边栏 | 1. 刷新后侧边栏仍保持紧凑模式，设置已持久化。<br>1. 系统重定向到登录页面。<br>1. 侧边栏在看板视图中也保持紧凑宽度 | `docs/For_Users/settings.md#Preferences`: "The option 'Compact sidebar' let's you choose the style of your sidebar (applicable for both settings and board sidebars). If you enable it, you sidebar will be slim. This option is great if you prefer minimalistic design and more room for your lists in the board view. If you disable it, the sidebar will be bulkier, which might be useful if you have long project names."<br>`docs/For_Users/settings.md#Preferences`: "Toggle the Compact Sidebar option to make the sidebar narrower"<br>`依据通用经验`: 持久化验证、未登录访问。 |
