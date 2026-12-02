# 切换过滤模式（Projects/Boards）
by: case_designer, case_prospector
功能点编码: fu-sidebar-filter-switch-mode

## 关联功能
- 编码: fu-sidebar-filter-switch-mode
- 模块: For Users
- 依赖前置功能点: fc-account-local-login

## 前置条件
用户已登录，侧边栏可见
用户已登录，侧边栏可见，且侧边栏过滤功能可用。

## 用例列表

### 切换到项目过滤模式 [正向]
步骤:
1. 在侧边栏过滤区域，点击切换图标（两个箭头带字母的图标）。
2. 选择/切换到项目（P）模式。

预期:
1. 图标显示为 P，表示当前过滤对象为项目。
2. 在过滤输入框中输入关键词时，仅匹配项目名称。

### 切换到看板过滤模式 [正向]
步骤:
1. 点击切换图标，选择/切换到看板（B）模式。

预期:
1. 图标显示为 B，表示当前过滤对象为看板。
2. 在过滤输入框中输入关键词时，仅匹配看板名称。

### 切换模式时保留过滤关键词 [边界]
步骤:
1. 在项目模式下输入某个关键词。
2. 切换到看板模式。

预期:
1. 过滤输入框中的关键词保留，侧边栏立即按看板模式重新过滤显示。

### 未登录用户尝试切换 [负向]
步骤:
1. 未登录用户尝试操作过滤模式切换。

预期:
1. 系统重定向到登录页面。

### 切换到 Projects 过滤模式 [正向]
步骤:
1. 在侧边栏过滤区域，点击 "Projects" 选项/标签
2. 在过滤框中输入关键词

预期:
1. 侧边栏仅显示匹配的项目名称，看板不显示

### 切换到 Boards 过滤模式 [替代]
步骤:
1. 在侧边栏过滤区域，点击 "Boards" 选项/标签
2. 在过滤框中输入关键词

预期:
1. 侧边栏仅显示匹配的看板名称，项目容器可能被展开以显示匹配的看板

### 在 Boards 模式下无匹配 [边界]
步骤:
1. 切换到 Boards 模式
2. 输入不存在的关键词

预期:
1. 侧边栏显示为空或提示无匹配的看板

## 来源依据
- `docs/For_Users/sidebar.md#Sidebar`: "The two arrows icon with a letter indicates which structure is being filtered: projects (P) or boards (B). To switch, click on the icon."
- `依据通用经验`: 模式切换时状态保持、未登录访问。
- `docs/For_Users/sidebar.md#Sidebar`: "Switch between Projects and Boards filter modes using the tabs above the filter input"
- `依据通用经验`: 侧边栏过滤可能支持 Projects/Boards 两种模式切换

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 切换过滤模式（Projects/Boards）_正向 | for_users | 用户已登录，侧边栏可见 用户已登录，侧边栏可见，且侧边栏过滤功能可用。 | 1. 在侧边栏过滤区域，点击切换图标（两个箭头带字母的图标）。<br>2. 选择/切换到项目（P）模式。<br>1. 点击切换图标，选择/切换到看板（B）模式。<br>1. 在侧边栏过滤区域，点击 "Projects" 选项/标签<br>2. 在过滤框中输入关键词<br>1. 在侧边栏过滤区域，点击 "Boards" 选项/标签<br>2. 在过滤框中输入关键词 | 1. 图标显示为 P，表示当前过滤对象为项目。<br>2. 在过滤输入框中输入关键词时，仅匹配项目名称。<br>1. 图标显示为 B，表示当前过滤对象为看板。<br>2. 在过滤输入框中输入关键词时，仅匹配看板名称。<br>1. 侧边栏仅显示匹配的项目名称，看板不显示<br>1. 侧边栏仅显示匹配的看板名称，项目容器可能被展开以显示匹配的看板 | `docs/For_Users/sidebar.md#Sidebar`: "The two arrows icon with a letter indicates which structure is being filtered: projects (P) or boards (B). To switch, click on the icon."<br>`docs/For_Users/sidebar.md#Sidebar`: "Switch between Projects and Boards filter modes using the tabs above the filter input"<br>`依据通用经验`: 模式切换时状态保持、未登录访问。<br>`依据通用经验`: 侧边栏过滤可能支持 Projects/Boards 两种模式切换 |
| 切换过滤模式（Projects/Boards）_反向 | for_users | 用户已登录，侧边栏可见 用户已登录，侧边栏可见，且侧边栏过滤功能可用。 | 1. 在项目模式下输入某个关键词。<br>2. 切换到看板模式。<br>1. 未登录用户尝试操作过滤模式切换。<br>1. 切换到 Boards 模式<br>2. 输入不存在的关键词 | 1. 过滤输入框中的关键词保留，侧边栏立即按看板模式重新过滤显示。<br>1. 系统重定向到登录页面。<br>1. 侧边栏显示为空或提示无匹配的看板 | `docs/For_Users/sidebar.md#Sidebar`: "The two arrows icon with a letter indicates which structure is being filtered: projects (P) or boards (B). To switch, click on the icon."<br>`docs/For_Users/sidebar.md#Sidebar`: "Switch between Projects and Boards filter modes using the tabs above the filter input"<br>`依据通用经验`: 模式切换时状态保持、未登录访问。<br>`依据通用经验`: 侧边栏过滤可能支持 Projects/Boards 两种模式切换 |
