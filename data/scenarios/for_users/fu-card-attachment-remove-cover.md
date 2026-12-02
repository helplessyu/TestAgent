# 移除卡片封面
by: case_designer, case_prospector
功能点编码: fu-card-attachment-remove-cover

## 关联功能
- 编码: fu-card-attachment-remove-cover
- 模块: For Users
- 依赖前置功能点: fc-board-view, fu-list-create, fc-card-open-detail

## 前置条件
用户已登录且已进入某看板视图；当前卡片详情已打开；卡片已存在设为封面的图片附件。
用户已登录，已进入卡片详情视图，且卡片已设置封面附件

## 用例列表

### 移除当前封面 [正向]
步骤:
1. 在卡片详情 Attachments 区域，找到当前设为封面的图片附件。
2. 点击该附件旁的 "Remove cover" 按钮。

预期:
1. 封面图片从卡片封面区域移除。
2. 看板列表视图中的卡片封面同步消失。
3. 附件本身仍保留在 Attachments 区域，未被删除。

### 移除后重新设置封面 [替代]
步骤:
1. 点击 "Remove cover" 移除当前封面。
2. 点击同一附件或其他图片附件旁的 "Make cover" 按钮。

预期:
1. 原封面被成功移除。
2. 新选择的图片被设为封面，卡片详情和列表视图同步更新。

### 对未设封面的卡片移除封面 [边界]
步骤:
1. 进入一个没有设置任何封面的卡片详情。
2. 查看 Attachments 区域。

预期:
1. "Remove cover" 按钮不可见或呈禁用状态（若存在该按钮）。
2. 卡片无封面，列表视图显示为普通卡片。

### 移除已设置的封面 [正向]
步骤:
1. 打开卡片详情视图
2. 在 Description 区找到被设为封面的附件
3. 点击附件旁的 "Remove Cover" 按钮

预期:
1. 封面被移除，卡片在看板视图中不再显示封面缩略图
2. 附件本身仍然保留在卡片中，仅取消封面状态

### 封面移除后重新设置 [替代]
步骤:
1. 移除当前封面
2. 选择另一附件点击 "Set Cover"

预期:
1. 新附件成为封面，卡片在看板视图中显示新的封面缩略图

### 尝试移除未设置封面的附件 [负向]
步骤:
1. 找到一个未设为封面的普通附件
2. 查看其操作按钮

预期:
1. 该附件旁显示 "Set Cover" 按钮，而非 "Remove Cover"
2. 无移除封面操作可执行

## 来源依据
- `docs/For_Users/card.md#Card options`: "To remove cover, use `Remove cover` button."
- `docs/For_Users/card.md#Attachments`: "Clicking on `Set Cover` will set selected image as cover of the card. If the item is already cover, button label will change to `Remove Cover` and you can change cover or completely remove it."
- `依据通用经验`: 封面移除操作通常不影响附件本身的存在

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 移除卡片封面_正向 | for_users | 用户已登录且已进入某看板视图；当前卡片详情已打开；卡片已存在设为封面的图片附件。 用户已登录，已进入卡片详情视图，且卡片已设置封面附件 | 1. 在卡片详情 Attachments 区域，找到当前设为封面的图片附件。<br>2. 点击该附件旁的 "Remove cover" 按钮。<br>1. 点击 "Remove cover" 移除当前封面。<br>2. 点击同一附件或其他图片附件旁的 "Make cover" 按钮。<br>1. 打开卡片详情视图<br>2. 在 Description 区找到被设为封面的附件<br>3. 点击附件旁的 "Remove Cover" 按钮<br>1. 移除当前封面<br>2. 选择另一附件点击 "Set Cover" | 1. 封面图片从卡片封面区域移除。<br>2. 看板列表视图中的卡片封面同步消失。<br>3. 附件本身仍保留在 Attachments 区域，未被删除。<br>1. 原封面被成功移除。<br>2. 新选择的图片被设为封面，卡片详情和列表视图同步更新。<br>1. 封面被移除，卡片在看板视图中不再显示封面缩略图<br>2. 附件本身仍然保留在卡片中，仅取消封面状态<br>1. 新附件成为封面，卡片在看板视图中显示新的封面缩略图 | `docs/For_Users/card.md#Card options`: "To remove cover, use `Remove cover` button."<br>`docs/For_Users/card.md#Attachments`: "Clicking on `Set Cover` will set selected image as cover of the card. If the item is already cover, button label will change to `Remove Cover` and you can change cover or completely remove it."<br>`依据通用经验`: 封面移除操作通常不影响附件本身的存在 |
| 移除卡片封面_反向 | for_users | 用户已登录且已进入某看板视图；当前卡片详情已打开；卡片已存在设为封面的图片附件。 用户已登录，已进入卡片详情视图，且卡片已设置封面附件 | 1. 进入一个没有设置任何封面的卡片详情。<br>2. 查看 Attachments 区域。<br>1. 找到一个未设为封面的普通附件<br>2. 查看其操作按钮 | 1. "Remove cover" 按钮不可见或呈禁用状态（若存在该按钮）。<br>2. 卡片无封面，列表视图显示为普通卡片。<br>1. 该附件旁显示 "Set Cover" 按钮，而非 "Remove Cover"<br>2. 无移除封面操作可执行 | `docs/For_Users/card.md#Card options`: "To remove cover, use `Remove cover` button."<br>`docs/For_Users/card.md#Attachments`: "Clicking on `Set Cover` will set selected image as cover of the card. If the item is already cover, button label will change to `Remove Cover` and you can change cover or completely remove it."<br>`依据通用经验`: 封面移除操作通常不影响附件本身的存在 |
