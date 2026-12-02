# 删除附件
by: case_designer, case_prospector
功能点编码: fu-card-attachment-delete

## 关联功能
- 编码: fu-card-attachment-delete
- 模块: For Users
- 依赖前置功能点: fc-board-view, fu-list-create, fc-card-open-detail

## 前置条件
用户已登录且已进入某看板视图；当前卡片详情已打开；卡片已存在至少一个附件。
用户已登录，已进入卡片详情视图，且卡片中已存在至少一个附件

## 用例列表

### 删除单个附件 [正向]
步骤:
1. 在卡片详情 Attachments 区域，悬停目标附件。
2. 点击出现的 `pencil` 图标。
3. 在下拉菜单中选择 "Delete attachment"。
4. 确认删除（如有确认弹窗）。

预期:
1. 悬停时显示 `pencil` 编辑图标。
2. 点击后弹出下拉菜单，包含 Delete attachment 选项。
3. 附件从 Attachments 区域移除，卡片封面（若该附件为封面）同步移除。
4. 看板列表视图中的卡片封面同步消失。

### 删除设为封面的图片附件 [边界]
步骤:
1. 将某图片附件设为卡片封面。
2. 删除该附件。

预期:
1. 附件被删除。
2. 卡片封面同时被移除，列表视图恢复为无封面状态。

### 删除最后一个附件后区域状态 [边界]
步骤:
1. 删除卡片中唯一的附件。
2. 观察 Attachments 区域。

预期:
1. 附件被成功删除。
2. Attachments 区域显示为空或提示 "No attachments"。

### 无权限用户尝试删除附件 [负向]
步骤:
1. 以 Viewer 角色登录（若无编辑权限）。
2. 悬停卡片附件。

预期:
1. `pencil` 图标不可见或不可点击。
2. 无法触发删除操作。

### 删除单个附件 [正向] （来自 case_prospector）
步骤:
1. 打开卡片详情视图
2. 在 Description 区找到已上传的附件
3. 点击附件旁的 "Delete" 按钮

预期:
1. 附件从卡片中移除，不再显示文件名
2. 再次打开卡片详情，确认该附件已不存在

### 删除多个附件 [正向]
步骤:
1. 确保卡片有多个附件
2. 依次点击每个附件旁的 Delete 按钮

预期:
1. 所有附件均被成功删除
2. Description 区不再显示任何附件

### 删除后重新添加同名附件 [边界]
步骤:
1. 删除一个名为 "report.pdf" 的附件
2. 再次上传名为 "report.pdf" 的文件

预期:
1. 新附件成功添加，系统不冲突
2. 新附件可正常下载和删除

## 来源依据
- `docs/For_Users/card.md#Card options`: "To remove the attachment completely, hover over it, click on the `pencil` icon and select `Delete attachment`."
- `docs/For_Users/card.md#Attachments`: "List of attached items is displayed along with file type, file name and its size. Clicking on file will start downloading process. You can delete it by clicking `Delete` button."
- `依据通用经验`: 附件管理通常支持逐个删除，无批量删除时须逐个操作

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 删除附件_正向 | for_users | 用户已登录且已进入某看板视图；当前卡片详情已打开；卡片已存在至少一个附件。 用户已登录，已进入卡片详情视图，且卡片中已存在至少一个附件 | 1. 在卡片详情 Attachments 区域，悬停目标附件。<br>2. 点击出现的 `pencil` 图标。<br>3. 在下拉菜单中选择 "Delete attachment"。<br>4. 确认删除（如有确认弹窗）。<br>1. 打开卡片详情视图<br>2. 在 Description 区找到已上传的附件<br>3. 点击附件旁的 "Delete" 按钮<br>1. 确保卡片有多个附件<br>2. 依次点击每个附件旁的 Delete 按钮 | 1. 悬停时显示 `pencil` 编辑图标。<br>2. 点击后弹出下拉菜单，包含 Delete attachment 选项。<br>3. 附件从 Attachments 区域移除，卡片封面（若该附件为封面）同步移除。<br>4. 看板列表视图中的卡片封面同步消失。<br>1. 附件从卡片中移除，不再显示文件名<br>2. 再次打开卡片详情，确认该附件已不存在<br>1. 所有附件均被成功删除<br>2. Description 区不再显示任何附件 | `docs/For_Users/card.md#Card options`: "To remove the attachment completely, hover over it, click on the `pencil` icon and select `Delete attachment`."<br>`docs/For_Users/card.md#Attachments`: "List of attached items is displayed along with file type, file name and its size. Clicking on file will start downloading process. You can delete it by clicking `Delete` button."<br>`依据通用经验`: 附件管理通常支持逐个删除，无批量删除时须逐个操作 |
| 删除附件_反向 | for_users | 用户已登录且已进入某看板视图；当前卡片详情已打开；卡片已存在至少一个附件。 用户已登录，已进入卡片详情视图，且卡片中已存在至少一个附件 | 1. 将某图片附件设为卡片封面。<br>2. 删除该附件。<br>1. 删除卡片中唯一的附件。<br>2. 观察 Attachments 区域。<br>1. 以 Viewer 角色登录（若无编辑权限）。<br>2. 悬停卡片附件。<br>1. 删除一个名为 "report.pdf" 的附件<br>2. 再次上传名为 "report.pdf" 的文件 | 1. 附件被删除。<br>2. 卡片封面同时被移除，列表视图恢复为无封面状态。<br>1. 附件被成功删除。<br>2. Attachments 区域显示为空或提示 "No attachments"。<br>1. `pencil` 图标不可见或不可点击。<br>2. 无法触发删除操作。<br>1. 新附件成功添加，系统不冲突<br>2. 新附件可正常下载和删除 | `docs/For_Users/card.md#Card options`: "To remove the attachment completely, hover over it, click on the `pencil` icon and select `Delete attachment`."<br>`docs/For_Users/card.md#Attachments`: "List of attached items is displayed along with file type, file name and its size. Clicking on file will start downloading process. You can delete it by clicking `Delete` button."<br>`依据通用经验`: 附件管理通常支持逐个删除，无批量删除时须逐个操作 |
