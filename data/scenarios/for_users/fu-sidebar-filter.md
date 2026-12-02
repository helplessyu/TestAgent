# 过滤项目或看板
by: case_designer, case_prospector
功能点编码: fu-sidebar-filter

## 关联功能
- 编码: fu-sidebar-filter
- 模块: For Users
- 依赖前置功能点: fc-account-local-login

## 前置条件
用户已登录，侧边栏可见
用户已登录，侧边栏可见，且侧边栏中存在至少一个项目或看板。

## 用例列表

### 按关键词过滤项目 [正向]
步骤:
1. 在侧边栏顶部的过滤输入框（Filter projects...）中输入关键词。
2. 观察侧边栏列表变化。

预期:
1. 侧边栏中仅显示名称包含该关键词的项目/看板。
2. 不匹配的项目/看板被隐藏。

### 按中间部分关键词过滤 [替代]
步骤:
1. 输入某个项目/看板名称的中间部分字符（例如：项目名为 "ProjectAlpha"，输入 "Alpha"）。

预期:
1. 侧边栏正确匹配并显示 "ProjectAlpha"。

### 清除过滤 [替代]
步骤:
1. 在过滤输入框右侧点击 "x" 图标。

预期:
1. 过滤条件被清除。
2. 侧边栏恢复显示全部项目/看板。

### 输入不存在的关键词 [边界]
步骤:
1. 输入一个不存在于任何项目/看板名称中的字符串。

预期:
1. 侧边栏显示空状态或提示无匹配结果。

### 未登录用户尝试过滤 [负向]
步骤:
1. 未登录用户直接访问侧边栏过滤功能。

预期:
1. 系统重定向到登录页面。

### 在 Filter projects 输入关键词过滤 [正向]
步骤:
1. 在侧边栏顶部找到 "Filter projects..." 输入框
2. 输入项目名称关键词（如 "Get"）
3. 观察侧边栏中显示的项目/看板

预期:
1. 侧边栏实时过滤，仅显示匹配的项目或看板
2. 不匹配的项目/看板被隐藏

### 无匹配结果过滤 [边界]
步骤:
1. 在过滤框中输入不存在的关键词（如 "xyz123"）

预期:
1. 侧边栏显示为空或显示 "No results" 提示

### 使用特殊字符过滤 [负向]
步骤:
1. 输入包含特殊字符的关键词如 "<script>"

预期:
1. 系统正常过滤，不执行脚本，无 XSS 风险

## 来源依据
- `docs/For_Users/sidebar.md#Sidebar`: "You can filter your projects or boards using the filtering function at the top of the sidebar... As you can see in the example below, filtering works also if you write the middle part of the word. To clear filtering, click on the 'x' icon."
- `依据通用经验`: 无匹配空状态、未登录访问。
- `docs/For_Users/sidebar.md#Sidebar`: "Use the Filter projects... input to search and filter your projects or boards"
- `依据实测观察`: 侧边栏顶部有 "Filter projects..." 输入框，可实时过滤

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 过滤项目或看板_正向 | for_users | 用户已登录，侧边栏可见 用户已登录，侧边栏可见，且侧边栏中存在至少一个项目或看板。 | 1. 在侧边栏顶部的过滤输入框（Filter projects...）中输入关键词。<br>2. 观察侧边栏列表变化。<br>1. 输入某个项目/看板名称的中间部分字符（例如：项目名为 "ProjectAlpha"，输入 "Alpha"）。<br>1. 在过滤输入框右侧点击 "x" 图标。<br>1. 在侧边栏顶部找到 "Filter projects..." 输入框<br>2. 输入项目名称关键词（如 "Get"）<br>3. 观察侧边栏中显示的项目/看板 | 1. 侧边栏中仅显示名称包含该关键词的项目/看板。<br>2. 不匹配的项目/看板被隐藏。<br>1. 侧边栏正确匹配并显示 "ProjectAlpha"。<br>1. 过滤条件被清除。<br>2. 侧边栏恢复显示全部项目/看板。<br>1. 侧边栏实时过滤，仅显示匹配的项目或看板<br>2. 不匹配的项目/看板被隐藏 | `docs/For_Users/sidebar.md#Sidebar`: "You can filter your projects or boards using the filtering function at the top of the sidebar... As you can see in the example below, filtering works also if you write the middle part of the word. To clear filtering, click on the 'x' icon."<br>`docs/For_Users/sidebar.md#Sidebar`: "Use the Filter projects... input to search and filter your projects or boards"<br>`依据通用经验`: 无匹配空状态、未登录访问。 |
| 过滤项目或看板_反向 | for_users | 用户已登录，侧边栏可见 用户已登录，侧边栏可见，且侧边栏中存在至少一个项目或看板。 | 1. 输入一个不存在于任何项目/看板名称中的字符串。<br>1. 未登录用户直接访问侧边栏过滤功能。<br>1. 在过滤框中输入不存在的关键词（如 "xyz123"）<br>1. 输入包含特殊字符的关键词如 "＜script＞" | 1. 侧边栏显示空状态或提示无匹配结果。<br>1. 系统重定向到登录页面。<br>1. 侧边栏显示为空或显示 "No results" 提示<br>1. 系统正常过滤，不执行脚本，无 XSS 风险 | `docs/For_Users/sidebar.md#Sidebar`: "You can filter your projects or boards using the filtering function at the top of the sidebar... As you can see in the example below, filtering works also if you write the middle part of the word. To clear filtering, click on the 'x' icon."<br>`docs/For_Users/sidebar.md#Sidebar`: "Use the Filter projects... input to search and filter your projects or boards"<br>`依据通用经验`: 无匹配空状态、未登录访问。 |
