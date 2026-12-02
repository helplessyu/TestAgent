# 展开/收起项目内看板列表
by: case_designer, case_prospector
功能点编码: fu-sidebar-toggle-boards

## 关联功能
- 编码: fu-sidebar-toggle-boards
- 模块: For Users
- 依赖前置功能点: fc-sidebar-hide-boards

## 前置条件
- 侧边栏中至少存在一个项目
- 侧边栏处于显示状态（未通过 Hide Sidebar 收起整个侧边栏）
- 左侧边栏处于可见状态
- 用户已成功登录系统并进入 Dashboard 页面
- 用户已登录并进入 Dashboard 页面
- 用户至少拥有一个可访问的项目

## 用例列表

### 通过三角形按钮展开项目内看板列表 [正向]
步骤:
1. 在 Dashboard 页面左侧边栏的项目列表中，找到目标项目名称
2. 点击项目名称左侧的三角形按钮
3. 观察项目下方看板列表的展开状态

预期:
1. 三角形按钮从指向右变为指向下
2. 项目下方展开显示该项目内的所有看板（受用户访问权限与当前过滤条件限制）
3. 看板名称以可点击链接形式展示

### 通过三角形按钮收起项目内看板列表 [正向]
步骤:
1. 在已展开看板列表的项目上，点击项目名称左侧的三角形按钮
2. 观察项目下方的看板列表状态

预期:
1. 三角形按钮从指向下变为指向右
2. 项目下方的看板列表被收起，不再显示

### 过滤激活状态下展开项目看板列表 [替代]
步骤:
1. 在侧边栏过滤输入框中输入关键词，激活过滤条件
2. 点击某项目左侧的三角形按钮展开看板列表

预期:
1. 项目下方仅显示符合过滤条件的看板
2. 不符合过滤条件的看板被隐藏，不显示在该项目下

### 切换侧边栏过滤模式为 Boards [正向/实测分歧]
步骤:
1. 在 Dashboard 页面左侧边栏，观察过滤输入框右侧的切换按钮（两个箭头图标，当前显示 P）
2. 点击切换按钮
3. 观察输入框及过滤状态变化

预期:
1. 输入框 placeholder 从 "Filter projects..." 变为 "Filter boards..."
2. 按钮 title 提示为 "Toggle filter: boards/projects [Tab]"
3. 过滤模式切换为 Boards 模式，后续输入关键词将仅过滤看板

### 切换侧边栏过滤模式回 Projects [正向/实测分歧]
步骤:
1. 在 Boards 过滤模式下，点击切换按钮
2. 观察输入框及过滤状态变化

预期:
1. 输入框 placeholder 从 "Filter boards..." 变为 "Filter projects..."
2. 过滤模式恢复为 Projects 模式

### Boards 模式下输入关键词过滤 [替代]
步骤:
1. 将过滤模式切换为 Boards
2. 在输入框中输入关键词（可尝试单词中间部分，如 "earn" 匹配 "Learn"）

预期:
1. 侧边栏仅显示名称包含关键词的看板
2. 统计标签显示匹配结果数量（如 "1 board (1/1 project)"）
3. 出现 "Clear filter" 按钮可清除过滤条件

### 点击 Clear filter 清除过滤条件 [替代]
步骤:
1. 在任意过滤模式下输入关键词并看到过滤结果
2. 点击 "Clear filter"（x 图标）按钮

预期:
1. 输入框内容被清空
2. 侧边栏恢复显示全部项目或看板
3. 过滤统计标签消失或恢复默认

### 展开无看板的项目 [边界]
步骤:
1. 在侧边栏找到一个不含任何看板的项目
2. 点击该项目左侧的三角形按钮

预期:
1. 三角形按钮状态变化（指向右变为指向下）
2. 项目下方不显示任何看板列表或显示空状态提示

### 对仅有部分访问权限的项目展开看板列表 [边界]
步骤:
1. 点击用户仅有部分看板访问权限的项目左侧三角形按钮
2. 观察展开的看板列表

预期:
1. 项目下方仅显示用户有访问权限的看板
2. 无权限访问的看板不在列表中展示

### 快速连续点击三角形按钮 [边界]
步骤:
1. 快速连续两次点击同一项目的三角形按钮

预期:
1. 系统未出现错误或加载异常
2. 看板列表最终状态与最后一次点击意图一致（展开或收起）

### 输入超长关键词过滤 [边界]
步骤:
1. 在过滤输入框中输入超过 100 个字符的超长字符串

预期:
1. 系统未崩溃或报错
2. 若无可匹配项，侧边栏显示空结果或提示无匹配内容

### 输入特殊字符过滤 [边界]
步骤:
1. 在过滤输入框中输入特殊字符（如尖括号或脚本片段）

预期:
1. 系统未执行脚本，未出现 XSS 漏洞
2. 若无匹配项，正常显示空结果

### 使用 Tab 键切换过滤按钮焦点 [边界]
步骤:
1. 将焦点置于过滤输入框或切换按钮上
2. 按 Tab 键

预期:
1. 焦点正确切换至切换按钮或输入框
2. 若按钮获得焦点，按 Enter 可触发模式切换

### 无匹配结果时展开项目 [负向]
步骤:
1. 输入一个不存在的关键词进行过滤
2. 确认侧边栏无匹配项目或看板
3. 观察是否仍可点击项目三角形按钮

预期:
1. 无可匹配内容时，项目列表为空或提示无结果
2. 不存在可点击的三角形按钮，或按钮不可交互

### 未登录用户访问侧边栏 [负向]
步骤:
1. 在未登录状态下尝试直接访问 Dashboard 页面或包含侧边栏的页面

预期:
1. 系统重定向至登录页面
2. 侧边栏及看板列表不可见

### 收起指定项目的看板列表 [正向]
步骤:
1. 在 Dashboard 页面左侧边栏中，找到任意项目（如 Getting started）
2. 点击该项目标题右侧的 "Hide boards" 小按钮

预期:
1. 该项目下方的看板列表被收起，不再显示任何看板名称
2. "Hide boards" 按钮变为 "Show boards" 按钮
3. 页面其他项目不受影响
4. 通过 WebSocket 发送 patch 请求更新 isCollapsed 为 true

### 展开指定项目的看板列表 [正向]
步骤:
1. 在 Dashboard 页面左侧边栏中，找到已收起看板列表的项目
2. 点击该项目标题右侧的 "Show boards" 小按钮

预期:
1. 该项目下方的看板列表重新展开，显示该项目下的所有看板
2. "Show boards" 按钮变为 "Hide boards" 按钮
3. 页面其他项目不受影响
4. 通过 WebSocket 发送 patch 请求更新 isCollapsed 为 false

### 多项目各自独立展开/收起 [边界]
步骤:
1. 确保侧边栏中存在两个及以上项目
2. 收起项目 A 的看板列表
3. 保持项目 B 的看板列表展开
4. 刷新页面

预期:
1. 项目 A 保持收起状态，按钮显示 "Show boards"
2. 项目 B 保持展开状态，按钮显示 "Hide boards"
3. 各项目的展开/收起状态互不影响，独立持久化到服务器

### 项目下无看板时的展开/收起 [边界]
步骤:
1. 创建一个没有任何看板的项目
2. 点击该项目的 "Hide boards" 按钮
3. 再点击 "Show boards" 按钮

预期:
1. 收起后项目下方不显示任何看板（与有看板时行为一致）
2. 按钮状态正常切换
3. 展开后项目下方仅显示 "Reorder boards within the project" 按钮，无看板条目

### 快速连续点击展开/收起按钮 [边界]
步骤:
1. 找到一个已展开的项目
2. 快速连续两次点击 "Hide boards" 按钮

预期:
1. 第一次点击后看板列表收起，按钮变为 "Show boards"
2. 第二次点击后看板列表展开，按钮变回 "Hide boards"
3. 系统无报错，无异常提示

## 来源依据
- `docs/For_Users/sidebar.md#Sidebar`: "All the time while using the 4ga Boards you can use the sidebar. It let's you quickly manage and navigate thorough your projects and boards."
- `docs/For_Users/sidebar.md#Some actions you can perform within sidebar`: "You can show/hide the boards in projects using triangle button on the left of the project name. It will show all of the boards within this project that you have access to (unless there is an active filtering hiding some of them)."
- `docs/For_Users/sidebar.md#Some actions you can perform within sidebar`: "You can filter your projects or boards using the filtering function at the top of the sidebar. The two arrows icon with a letter indicates which structure is being filtered: projects (P) or boards (B). To switch, click on the icon. As you can see in the example below, filtering works also if you write the middle part of the word. To clear filtering, click on the 'x' icon."
- `依据通用经验（实测层面分歧）`: 实测记录的行为（P/B 过滤模式切换、关键词过滤、Clear filter）与文档功能点名称「展开/收起项目内看板列表」所指语义存在分歧，视为同一编码下合并的两类行为。
- `依据通用经验`: 空值/超长关键词/特殊字符过滤/未登录访问/快速连续点击等典型异常场景。
- `依据实测观察`: 侧边栏中每个项目标题旁均有一个小按钮，默认展开时显示为 "Hide boards"，收起后显示为 "Show boards"
- `依据实测观察`: 状态通过 WebSocket PATCH 请求持久化到服务器（字段 isCollapsed），刷新页面后状态保持
- `依据实测观察`: 项目名称本身为链接，点击后跳转至项目详情页，不具备展开/收起看板列表功能
- `依据通用经验`: 快速连续点击同一按钮应无异常，最终状态以最后一次点击为准

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 展开/收起项目内看板列表_正向 | for_users | - 侧边栏中至少存在一个项目 - 侧边栏处于显示状态（未通过 Hide Sidebar 收起整个侧边栏） - 左侧边栏处于可见状态 - 用户已成功登录系统并进入 Dashboard 页面 - 用户已登录并进入 Dashboard 页面 - 用户至少拥有一个可访问的项目 | 1. 在 Dashboard 页面左侧边栏的项目列表中，找到目标项目名称<br>2. 点击项目名称左侧的三角形按钮<br>3. 观察项目下方看板列表的展开状态<br>1. 在已展开看板列表的项目上，点击项目名称左侧的三角形按钮<br>2. 观察项目下方的看板列表状态<br>1. 在侧边栏过滤输入框中输入关键词，激活过滤条件<br>2. 点击某项目左侧的三角形按钮展开看板列表<br>1. 将过滤模式切换为 Boards<br>2. 在输入框中输入关键词（可尝试单词中间部分，如 "earn" 匹配 "Learn"）<br>1. 在任意过滤模式下输入关键词并看到过滤结果<br>2. 点击 "Clear filter"（x 图标）按钮<br>1. 在 Dashboard 页面左侧边栏中，找到任意项目（如 Getting started）<br>2. 点击该项目标题右侧的 "Hide boards" 小按钮<br>1. 在 Dashboard 页面左侧边栏中，找到已收起看板列表的项目<br>2. 点击该项目标题右侧的 "Show boards" 小按钮 | 1. 三角形按钮从指向右变为指向下<br>2. 项目下方展开显示该项目内的所有看板（受用户访问权限与当前过滤条件限制）<br>3. 看板名称以可点击链接形式展示<br>1. 三角形按钮从指向下变为指向右<br>2. 项目下方的看板列表被收起，不再显示<br>1. 项目下方仅显示符合过滤条件的看板<br>2. 不符合过滤条件的看板被隐藏，不显示在该项目下<br>1. 侧边栏仅显示名称包含关键词的看板<br>2. 统计标签显示匹配结果数量（如 "1 board (1/1 project)"）<br>3. 出现 "Clear filter" 按钮可清除过滤条件<br>1. 输入框内容被清空<br>2. 侧边栏恢复显示全部项目或看板<br>3. 过滤统计标签消失或恢复默认<br>1. 该项目下方的看板列表被收起，不再显示任何看板名称<br>2. "Hide boards" 按钮变为 "Show boards" 按钮<br>3. 页面其他项目不受影响<br>4. 通过 WebSocket 发送 patch 请求更新 isCollapsed 为 true<br>1. 该项目下方的看板列表重新展开，显示该项目下的所有看板<br>2. "Show boards" 按钮变为 "Hide boards" 按钮<br>3. 页面其他项目不受影响<br>4. 通过 WebSocket 发送 patch 请求更新 isCollapsed 为 false | `docs/For_Users/sidebar.md#Sidebar`: "All the time while using the 4ga Boards you can use the sidebar. It let's you quickly manage and navigate thorough your projects and boards."<br>`docs/For_Users/sidebar.md#Some actions you can perform within sidebar`: "You can show/hide the boards in projects using triangle button on the left of the project name. It will show all of the boards within this project that you have access to (unless there is an active filtering hiding some of them)."<br>`docs/For_Users/sidebar.md#Some actions you can perform within sidebar`: "You can filter your projects or boards using the filtering function at the top of the sidebar. The two arrows icon with a letter indicates which structure is being filtered: projects (P) or boards (B). To switch, click on the icon. As you can see in the example below, filtering works also if you write the middle part of the word. To clear filtering, click on the 'x' icon."<br>`依据通用经验（实测层面分歧）`: 实测记录的行为（P/B 过滤模式切换、关键词过滤、Clear filter）与文档功能点名称「展开/收起项目内看板列表」所指语义存在分歧，视为同一编码下合并的两类行为。<br>`依据通用经验`: 空值/超长关键词/特殊字符过滤/未登录访问/快速连续点击等典型异常场景。<br>`依据通用经验`: 快速连续点击同一按钮应无异常，最终状态以最后一次点击为准 |
| 展开/收起项目内看板列表_反向 | for_users | - 侧边栏中至少存在一个项目 - 侧边栏处于显示状态（未通过 Hide Sidebar 收起整个侧边栏） - 左侧边栏处于可见状态 - 用户已成功登录系统并进入 Dashboard 页面 - 用户已登录并进入 Dashboard 页面 - 用户至少拥有一个可访问的项目 | 1. 在侧边栏找到一个不含任何看板的项目<br>2. 点击该项目左侧的三角形按钮<br>1. 点击用户仅有部分看板访问权限的项目左侧三角形按钮<br>2. 观察展开的看板列表<br>1. 快速连续两次点击同一项目的三角形按钮<br>1. 在过滤输入框中输入超过 100 个字符的超长字符串<br>1. 在过滤输入框中输入特殊字符（如尖括号或脚本片段）<br>1. 将焦点置于过滤输入框或切换按钮上<br>2. 按 Tab 键<br>1. 输入一个不存在的关键词进行过滤<br>2. 确认侧边栏无匹配项目或看板<br>3. 观察是否仍可点击项目三角形按钮<br>1. 在未登录状态下尝试直接访问 Dashboard 页面或包含侧边栏的页面<br>1. 确保侧边栏中存在两个及以上项目<br>2. 收起项目 A 的看板列表<br>3. 保持项目 B 的看板列表展开<br>4. 刷新页面<br>1. 创建一个没有任何看板的项目<br>2. 点击该项目的 "Hide boards" 按钮<br>3. 再点击 "Show boards" 按钮<br>1. 找到一个已展开的项目<br>2. 快速连续两次点击 "Hide boards" 按钮 | 1. 三角形按钮状态变化（指向右变为指向下）<br>2. 项目下方不显示任何看板列表或显示空状态提示<br>1. 项目下方仅显示用户有访问权限的看板<br>2. 无权限访问的看板不在列表中展示<br>1. 系统未出现错误或加载异常<br>2. 看板列表最终状态与最后一次点击意图一致（展开或收起）<br>1. 系统未崩溃或报错<br>2. 若无可匹配项，侧边栏显示空结果或提示无匹配内容<br>1. 系统未执行脚本，未出现 XSS 漏洞<br>2. 若无匹配项，正常显示空结果<br>1. 焦点正确切换至切换按钮或输入框<br>2. 若按钮获得焦点，按 Enter 可触发模式切换<br>1. 无可匹配内容时，项目列表为空或提示无结果<br>2. 不存在可点击的三角形按钮，或按钮不可交互<br>1. 系统重定向至登录页面<br>2. 侧边栏及看板列表不可见<br>1. 项目 A 保持收起状态，按钮显示 "Show boards"<br>2. 项目 B 保持展开状态，按钮显示 "Hide boards"<br>3. 各项目的展开/收起状态互不影响，独立持久化到服务器<br>1. 收起后项目下方不显示任何看板（与有看板时行为一致）<br>2. 按钮状态正常切换<br>3. 展开后项目下方仅显示 "Reorder boards within the project" 按钮，无看板条目<br>1. 第一次点击后看板列表收起，按钮变为 "Show boards"<br>2. 第二次点击后看板列表展开，按钮变回 "Hide boards"<br>3. 系统无报错，无异常提示 | `docs/For_Users/sidebar.md#Sidebar`: "All the time while using the 4ga Boards you can use the sidebar. It let's you quickly manage and navigate thorough your projects and boards."<br>`docs/For_Users/sidebar.md#Some actions you can perform within sidebar`: "You can show/hide the boards in projects using triangle button on the left of the project name. It will show all of the boards within this project that you have access to (unless there is an active filtering hiding some of them)."<br>`docs/For_Users/sidebar.md#Some actions you can perform within sidebar`: "You can filter your projects or boards using the filtering function at the top of the sidebar. The two arrows icon with a letter indicates which structure is being filtered: projects (P) or boards (B). To switch, click on the icon. As you can see in the example below, filtering works also if you write the middle part of the word. To clear filtering, click on the 'x' icon."<br>`依据通用经验（实测层面分歧）`: 实测记录的行为（P/B 过滤模式切换、关键词过滤、Clear filter）与文档功能点名称「展开/收起项目内看板列表」所指语义存在分歧，视为同一编码下合并的两类行为。<br>`依据通用经验`: 空值/超长关键词/特殊字符过滤/未登录访问/快速连续点击等典型异常场景。<br>`依据通用经验`: 快速连续点击同一按钮应无异常，最终状态以最后一次点击为准 |
