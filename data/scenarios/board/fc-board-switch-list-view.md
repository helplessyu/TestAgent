# 切换到列表视图
by: case_designer, case_prospector
功能点编码: fc-board-switch-list-view

## 关联功能
- 编码: fc-board-switch-list-view
- 模块: board
- 依赖前置功能点: fc-board-view

## 前置条件
用户已登录并进入看板主界面，当前处于看板视图。
用户已进入看板主界面，且当前正处看板视图模式。

## 用例列表

### 点击切换至列表视图 [正向]
步骤:
1. 在看板顶部工具栏点击 "Switch to List View" 按钮
2. 观察主区域布局变化

预期:
1. 主区域从看板视图切换为列表视图（扁平化表格或紧凑列表布局）
2. 各卡片信息正确渲染在同一列表内
3. 按钮状态变为当前视图已选中

### 使用快捷键切换视图 [替代]
步骤:
1. 按下对应的视图切换快捷键（若有）或通过浏览器刷新保持当前视图

预期:
1. 视图按快捷键指令完成切换
2. 布局与按钮状态同步更新

### 空看板切换视图 [边界]
步骤:
1. 进入一个无列表、无卡片的看板
2. 点击 "Switch to List View"

预期:
1. 视图正常切换为空列表视图
2. 不报错，保持空状态提示

### 无权限用户尝试切换视图 [负向]
步骤:
1. 以 Viewer 权限进入看板
2. 查找并尝试点击视图切换按钮

预期:
1. 视图切换按钮不可见或处于禁用状态
2. 无法触发视图切换

### 从看板视图切换到列表视图 [正向]
步骤:
1. 当前处于看板视图（Board View）
2. 点击 "Switch to List View" 按钮

预期:
1. "Switch to List View" 按钮变为激活状态（active）
2. 页面从看板形式切换为表格形式
3. 卡片以表格行形式展示，包含多列信息（Notifications、Done、Name、Labels、Members、List、Has Description、Attachment Count、Comment Count、Due Date、Earliest Due、Timer、Tasks）

### 在列表视图中操作 [替代]
步骤:
1. 切换到列表视图
2. 点击 "Edit List View" 按钮
3. 调整显示的列

预期:
1. 页面切换为表格形式
2. 弹出列表视图编辑界面
3. 用户可自定义显示的列

### 切换视图后卡片数据一致性 [边界]
步骤:
1. 在看板视图中对卡片进行筛选或排序
2. 点击 "Switch to List View" 切换到列表视图
3. 检查列表视图中的卡片数据

预期:
1. 列表视图正确显示卡片
2. 卡片数量和数据与看板视图一致
3. 分页控件正常工作

### 在无卡片看板中切换到列表视图 [负向]
步骤:
1. 进入一个没有卡片的看板
2. 点击 "Switch to List View" 按钮

预期:
1. 按钮变为激活状态
2. 表格显示为空或显示提示信息
3. 分页控件显示为 "1/1" 或空
4. 页面不出现错误或异常

## 来源依据
- `docs/For_Users/board.md#Board`: Board view is the main view of this app.
- `依据通用经验`: 视图切换边界与权限异常
- `依据实测观察`: 实测观察到点击 "Switch to List View" 按钮后，按钮变为激活状态，页面切换为表格视图，包含多列信息（Notifications、Done、Name、Labels 等），底部有分页控件。

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 切换到列表视图_正向 | board | 用户已登录并进入看板主界面，当前处于看板视图。 用户已进入看板主界面，且当前正处看板视图模式。 | 1. 在看板顶部工具栏点击 "Switch to List View" 按钮<br>2. 观察主区域布局变化<br>1. 按下对应的视图切换快捷键（若有）或通过浏览器刷新保持当前视图<br>1. 当前处于看板视图（Board View）<br>2. 点击 "Switch to List View" 按钮<br>1. 切换到列表视图<br>2. 点击 "Edit List View" 按钮<br>3. 调整显示的列 | 1. 主区域从看板视图切换为列表视图（扁平化表格或紧凑列表布局）<br>2. 各卡片信息正确渲染在同一列表内<br>3. 按钮状态变为当前视图已选中<br>1. 视图按快捷键指令完成切换<br>2. 布局与按钮状态同步更新<br>1. "Switch to List View" 按钮变为激活状态（active）<br>2. 页面从看板形式切换为表格形式<br>3. 卡片以表格行形式展示，包含多列信息（Notifications、Done、Name、Labels、Members、List、Has Description、Attachment Count、Comment Count、Due Date、Earliest Due、Timer、Tasks）<br>1. 页面切换为表格形式<br>2. 弹出列表视图编辑界面<br>3. 用户可自定义显示的列 | `docs/For_Users/board.md#Board`: Board view is the main view of this app.<br>`依据通用经验`: 视图切换边界与权限异常 |
| 切换到列表视图_反向 | board | 用户已登录并进入看板主界面，当前处于看板视图。 用户已进入看板主界面，且当前正处看板视图模式。 | 1. 进入一个无列表、无卡片的看板<br>2. 点击 "Switch to List View"<br>1. 以 Viewer 权限进入看板<br>2. 查找并尝试点击视图切换按钮<br>1. 在看板视图中对卡片进行筛选或排序<br>2. 点击 "Switch to List View" 切换到列表视图<br>3. 检查列表视图中的卡片数据<br>1. 进入一个没有卡片的看板<br>2. 点击 "Switch to List View" 按钮 | 1. 视图正常切换为空列表视图<br>2. 不报错，保持空状态提示<br>1. 视图切换按钮不可见或处于禁用状态<br>2. 无法触发视图切换<br>1. 列表视图正确显示卡片<br>2. 卡片数量和数据与看板视图一致<br>3. 分页控件正常工作<br>1. 按钮变为激活状态<br>2. 表格显示为空或显示提示信息<br>3. 分页控件显示为 "1/1" 或空<br>4. 页面不出现错误或异常 | `docs/For_Users/board.md#Board`: Board view is the main view of this app.<br>`依据通用经验`: 视图切换边界与权限异常 |
