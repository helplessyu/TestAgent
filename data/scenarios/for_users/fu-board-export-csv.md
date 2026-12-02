# 导出看板为 CSV
by: case_designer, case_prospector
功能点编码: fu-board-export-csv

## 关联功能
- 编码: fu-board-export-csv
- 模块: For Users
- 依赖前置功能点: fc-board-view

## 前置条件
用户已登录且已进入某看板视图；看板内可包含任意数量列表和卡片。
用户已登录且当前位于看板页面

## 用例列表

### 正常导出看板 CSV [正向]
步骤:
1. 在侧栏悬停目标看板名称，点击省略号菜单。
2. 选择 "Export Board" 或类似导出选项。
3. 浏览器自动下载 .csv 文件。

预期:
1. 侧栏菜单包含导出选项。
2. 触发文件下载。
3. 下载的 CSV 文件包含看板内的列表、卡片标题、标签、成员、到期日等结构化数据。

### 空看板导出为 CSV [边界]
步骤:
1. 进入一个新创建且无任何列表和卡片的看板。
2. 通过侧栏菜单选择导出。

预期:
1. 导出操作仍可执行。
2. 下载的 CSV 文件仅有表头或为空，不会报错。

### 含大量数据的看板导出 [边界]
步骤:
1. 进入包含大量列表和卡片（如超过 1000 张卡片）的看板。
2. 执行导出操作。

预期:
1. 导出操作可正常触发下载。
2. 文件大小在合理范围内，CSV 内容完整无截断。

### 无权限用户尝试导出 [负向]
步骤:
1. 以 Viewer 角色登录。
2. 悬停侧栏看板查看菜单。

预期:
1. 省略号菜单不可见或导出选项被隐藏。
2. 无法触发导出操作。

### 导出当前看板 [正向]
步骤:
1. 在看板页面点击菜单按钮（"..."）
2. 选择 "Export Board" 或导出选项
3. 选择 CSV 格式并确认
4. 等待文件下载

预期:
1. 菜单展开并显示导出选项
2. 提供格式选择（CSV）
3. 文件开始下载，包含看板数据

### 导出包含特定筛选的看板 [替代]
步骤:
1. 在看板上应用标签或成员筛选
2. 执行导出操作

预期:
1. 导出的 CSV 仅包含当前筛选条件下的卡片
2. 或导出全部数据（依实现而定）

### 空看板导出 [边界]
步骤:
1. 进入一个没有任何卡片的空看板
2. 执行导出操作

预期:
1. 导出的 CSV 文件仅包含表头，无数据行
2. 或系统提示看板为空

## 来源依据
- `docs/For_Users/board.md#Board additional options`: "If you wish, you can also export your board in .csv format here."
- `docs/For_Users/board.md#Board additional options`: Board additional options - Export Board
- `依据实测观察`: 菜单中包含导出选项，支持导出看板数据

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 导出看板为 CSV_正向 | for_users | 用户已登录且已进入某看板视图；看板内可包含任意数量列表和卡片。 用户已登录且当前位于看板页面 | 1. 在侧栏悬停目标看板名称，点击省略号菜单。<br>2. 选择 "Export Board" 或类似导出选项。<br>3. 浏览器自动下载 .csv 文件。<br>1. 在看板页面点击菜单按钮（"..."）<br>2. 选择 "Export Board" 或导出选项<br>3. 选择 CSV 格式并确认<br>4. 等待文件下载<br>1. 在看板上应用标签或成员筛选<br>2. 执行导出操作 | 1. 侧栏菜单包含导出选项。<br>2. 触发文件下载。<br>3. 下载的 CSV 文件包含看板内的列表、卡片标题、标签、成员、到期日等结构化数据。<br>1. 菜单展开并显示导出选项<br>2. 提供格式选择（CSV）<br>3. 文件开始下载，包含看板数据<br>1. 导出的 CSV 仅包含当前筛选条件下的卡片<br>2. 或导出全部数据（依实现而定） | `docs/For_Users/board.md#Board additional options`: "If you wish, you can also export your board in .csv format here."<br>`docs/For_Users/board.md#Board additional options`: Board additional options - Export Board |
| 导出看板为 CSV_反向 | for_users | 用户已登录且已进入某看板视图；看板内可包含任意数量列表和卡片。 用户已登录且当前位于看板页面 | 1. 进入一个新创建且无任何列表和卡片的看板。<br>2. 通过侧栏菜单选择导出。<br>1. 进入包含大量列表和卡片（如超过 1000 张卡片）的看板。<br>2. 执行导出操作。<br>1. 以 Viewer 角色登录。<br>2. 悬停侧栏看板查看菜单。<br>1. 进入一个没有任何卡片的空看板<br>2. 执行导出操作 | 1. 导出操作仍可执行。<br>2. 下载的 CSV 文件仅有表头或为空，不会报错。<br>1. 导出操作可正常触发下载。<br>2. 文件大小在合理范围内，CSV 内容完整无截断。<br>1. 省略号菜单不可见或导出选项被隐藏。<br>2. 无法触发导出操作。<br>1. 导出的 CSV 文件仅包含表头，无数据行<br>2. 或系统提示看板为空 | `docs/For_Users/board.md#Board additional options`: "If you wish, you can also export your board in .csv format here."<br>`docs/For_Users/board.md#Board additional options`: Board additional options - Export Board |
