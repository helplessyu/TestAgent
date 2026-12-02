# 用户列表翻页
by: case_designer, case_prospector
功能点编码: fc-admin-users-pagination

## 关联功能
- 编码: fc-admin-users-pagination
- 模块: 实例管理
- 依赖前置功能点: fc-admin-users-list

## 前置条件
1. 当前用户已以管理员身份登录系统。
2. 已成功导航至 "Settings: Users" 页面（/settings/users）。
3. 用户列表数据量超过每页显示数量（如大于25条）。
管理员已登录并进入 /settings/users 页面，用户总数超过当前每页显示数量（默认 25）。

## 用例列表

### 点击 Next Page 翻到下一页 [正向]
步骤:
1. 在 Users 页面观察分页控件，确认当前为第一页。
2. 点击 "Next Page" 按钮。

预期:
1. 列表加载第二页数据。
2. 页码指示器更新为当前页码。
3. 上一页数据不再显示。
4. First Page 和 Previous Page 按钮变为可用状态。

### 点击 Last Page 跳到最后一页 [正向]
步骤:
1. 在任意页码点击 "Last Page" 按钮。

预期:
1. 列表跳转至最后一页。
2. 页码指示器显示最后一页页码。
3. Next Page 和 Last Page 按钮变为禁用状态。

### 点击 Previous Page 返回上一页 [正向]
步骤:
1. 先通过 Next Page 导航至第二页。
2. 点击 "Previous Page" 按钮。

预期:
1. 列表返回第一页。
2. 页码指示器更新为第一页。
3. 数据与首次加载一致。

### 点击 First Page 返回首页 [正向]
步骤:
1. 在任意非第一页点击 "First Page" 按钮。

预期:
1. 列表返回第一页。
2. First Page 和 Previous Page 按钮变为禁用状态。
3. 页码指示器更新为第一页。

### 第一页时 Previous/First 按钮禁用 [边界]
步骤:
1. 确保当前位于第一页。
2. 观察 "First Page" 和 "Previous Page" 按钮状态。

预期:
1. 这两个按钮处于 disabled 状态，不可点击。
2. 尝试点击无响应，不产生任何请求。

### 最后一页时 Next/Last 按钮禁用 [边界]
步骤:
1. 导航至最后一页。
2. 观察 "Next Page" 和 "Last Page" 按钮状态。

预期:
1. 这两个按钮处于 disabled 状态，不可点击。
2. 尝试点击无响应，不产生任何请求。

### 用户总数不超过每页数时所有翻页按钮禁用 [边界]
步骤:
1. 确保用户总数小于或等于当前每页显示数量。
2. 观察分页控件区域。

预期:
1. First、Previous、Next、Last Page 四个按钮均处于 disabled 状态。
2. 页码指示器显示为第1页（或无分页指示）。

### 快速连续点击翻页按钮 [负向]
步骤:
1. 在列表加载或网络存在延迟的情况下，快速连续点击 "Next Page" 多次。

预期:
1. 系统按顺序加载各页，不出现数据错乱、重复加载或页码跳跃。
2. 最终以最后有效点击对应的页码为准。
3. 不产生并发请求导致的异常状态或报错。

### 点击 Next Page 翻到下一页 [正向] （来自 case_prospector）
步骤:
1. 进入 Users 页面，观察底部翻页控件。
2. 点击 "Next Page" 按钮。

预期:
1. 列表内容更新为下一页的用户数据。
2. 当前页码指示器更新为新的页码。
3. 若存在上一页，"Previous Page" 按钮变为可用状态。

### 点击 Last Page 跳至末页 [替代]
步骤:
1. 进入 Users 页面。
2. 点击 "Last Page" 按钮。

预期:
1. 列表内容更新为最后一页的用户数据。
2. 当前页码指示器显示为末页页码。
3. "Next Page" 和 "Last Page" 按钮变为 disabled 状态。

### 点击 First Page 返回首页 [替代]
步骤:
1. 进入 Users 页面后点击 "Last Page" 跳至末页。
2. 点击 "First Page" 按钮。

预期:
1. 列表内容更新为第一页的用户数据。
2. 当前页码指示器显示为 1。
3. "First Page" 和 "Previous Page" 按钮变为 disabled 状态。

### 在首页点击 Previous Page [边界]
步骤:
1. 确保当前位于首页。
2. 点击 "Previous Page" 按钮。

预期:
1. "Previous Page" 按钮处于 disabled 状态，点击无反应。
2. 列表内容保持不变。

### 在末页点击 Next Page [边界]
步骤:
1. 确保当前位于末页。
2. 点击 "Next Page" 按钮。

预期:
1. "Next Page" 按钮处于 disabled 状态，点击无反应。
2. 列表内容保持不变。

### 快速连续点击翻页按钮 [负向] （来自 case_prospector）
步骤:
1. 快速连续点击 "Next Page" 按钮多次。

预期:
1. 页面无错乱，列表按顺序逐页加载。
2. 无重复数据、跳页或页面报错。

## 来源依据
- `依据通用经验`: 用户列表翻页场景基于通用后台表格分页设计模式补充。KG 中未提供具体文档来源，docs/For_Users/settings.md 未覆盖实例管理功能。
- `依据通用经验`: 分页边界条件、并发点击防护属于通用列表组件规则。
- `依据实测观察`: 在 /settings/users 页面实测发现，分页控件包含 First Page、Previous Page、Next Page、Last Page 按钮，以及页码显示。当前页码高亮显示。当用户总数不超过每页显示数时，Next/Last Page 按钮处于 disabled 状态。

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 用户列表翻页_正向 | admin | 1. 当前用户已以管理员身份登录系统。 2. 已成功导航至 "Settings: Users" 页面（/settings/users）。 3. 用户列表数据量超过每页显示数量（如大于25条）。 管理员已登录并进入 /settings/users 页面，用户总数超过当前每页显示数量（默认 25）。 | 1. 在 Users 页面观察分页控件，确认当前为第一页。<br>2. 点击 "Next Page" 按钮。<br>1. 在任意页码点击 "Last Page" 按钮。<br>1. 先通过 Next Page 导航至第二页。<br>2. 点击 "Previous Page" 按钮。<br>1. 在任意非第一页点击 "First Page" 按钮。<br>1. 进入 Users 页面，观察底部翻页控件。<br>2. 点击 "Next Page" 按钮。<br>1. 进入 Users 页面。<br>2. 点击 "Last Page" 按钮。<br>1. 进入 Users 页面后点击 "Last Page" 跳至末页。<br>2. 点击 "First Page" 按钮。 | 1. 列表加载第二页数据。<br>2. 页码指示器更新为当前页码。<br>3. 上一页数据不再显示。<br>4. First Page 和 Previous Page 按钮变为可用状态。<br>1. 列表跳转至最后一页。<br>2. 页码指示器显示最后一页页码。<br>3. Next Page 和 Last Page 按钮变为禁用状态。<br>1. 列表返回第一页。<br>2. 页码指示器更新为第一页。<br>3. 数据与首次加载一致。<br>1. 列表返回第一页。<br>2. First Page 和 Previous Page 按钮变为禁用状态。<br>3. 页码指示器更新为第一页。<br>1. 列表内容更新为下一页的用户数据。<br>2. 当前页码指示器更新为新的页码。<br>3. 若存在上一页，"Previous Page" 按钮变为可用状态。<br>1. 列表内容更新为最后一页的用户数据。<br>2. 当前页码指示器显示为末页页码。<br>3. "Next Page" 和 "Last Page" 按钮变为 disabled 状态。<br>1. 列表内容更新为第一页的用户数据。<br>2. 当前页码指示器显示为 1。<br>3. "First Page" 和 "Previous Page" 按钮变为 disabled 状态。 | `依据通用经验`: 用户列表翻页场景基于通用后台表格分页设计模式补充。KG 中未提供具体文档来源，docs/For_Users/settings.md 未覆盖实例管理功能。<br>`依据通用经验`: 用户列表翻页场景基于通用后台表格分页设计模式补充。KG 中未提供具体文档来源，docs/For_Users/settings.md 未覆盖实例管理功能。<br>`依据通用经验`: 分页边界条件、并发点击防护属于通用列表组件规则。 |
| 用户列表翻页_反向 | admin | 1. 当前用户已以管理员身份登录系统。 2. 已成功导航至 "Settings: Users" 页面（/settings/users）。 3. 用户列表数据量超过每页显示数量（如大于25条）。 管理员已登录并进入 /settings/users 页面，用户总数超过当前每页显示数量（默认 25）。 | 1. 确保当前位于第一页。<br>2. 观察 "First Page" 和 "Previous Page" 按钮状态。<br>1. 导航至最后一页。<br>2. 观察 "Next Page" 和 "Last Page" 按钮状态。<br>1. 确保用户总数小于或等于当前每页显示数量。<br>2. 观察分页控件区域。<br>1. 在列表加载或网络存在延迟的情况下，快速连续点击 "Next Page" 多次。<br>1. 确保当前位于首页。<br>2. 点击 "Previous Page" 按钮。<br>1. 确保当前位于末页。<br>2. 点击 "Next Page" 按钮。<br>1. 快速连续点击 "Next Page" 按钮多次。 | 1. 这两个按钮处于 disabled 状态，不可点击。<br>2. 尝试点击无响应，不产生任何请求。<br>1. 这两个按钮处于 disabled 状态，不可点击。<br>2. 尝试点击无响应，不产生任何请求。<br>1. First、Previous、Next、Last Page 四个按钮均处于 disabled 状态。<br>2. 页码指示器显示为第1页（或无分页指示）。<br>1. 系统按顺序加载各页，不出现数据错乱、重复加载或页码跳跃。<br>2. 最终以最后有效点击对应的页码为准。<br>3. 不产生并发请求导致的异常状态或报错。<br>1. "Previous Page" 按钮处于 disabled 状态，点击无反应。<br>2. 列表内容保持不变。<br>1. "Next Page" 按钮处于 disabled 状态，点击无反应。<br>2. 列表内容保持不变。<br>1. 页面无错乱，列表按顺序逐页加载。<br>2. 无重复数据、跳页或页面报错。 | `依据通用经验`: 用户列表翻页场景基于通用后台表格分页设计模式补充。KG 中未提供具体文档来源，docs/For_Users/settings.md 未覆盖实例管理功能。<br>`依据通用经验`: 用户列表翻页场景基于通用后台表格分页设计模式补充。KG 中未提供具体文档来源，docs/For_Users/settings.md 未覆盖实例管理功能。<br>`依据通用经验`: 分页边界条件、并发点击防护属于通用列表组件规则。 |
