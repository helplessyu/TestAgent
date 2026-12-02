# 将图片附件设为卡片封面
by: case_designer, case_prospector
功能点编码: fu-card-attachment-set-cover

## 关联功能
- 编码: fu-card-attachment-set-cover
- 模块: For Users
- 依赖前置功能点: fc-board-view, fu-list-create, fc-card-open-detail

## 前置条件
用户已登录且已进入某看板视图；当前卡片详情已打开；卡片已存在至少一个图片附件。
用户已登录，已进入卡片详情视图，且卡片中已存在至少一个图片附件

## 用例列表

### 将图片附件设为封面 [正向]
步骤:
1. 在卡片详情 Attachments 区域，找到图片附件。
2. 点击该图片附件旁的 "Make cover" 按钮。

预期:
1. 图片被设为卡片封面，在卡片详情顶部或指定区域显示该图片。
2. 看板列表视图中的该卡片显示为封面图片缩略图。
3. 若此前已有封面，新图片替换旧封面。

### 切换封面图片 [替代]
步骤:
1. 在已设置封面的卡片中，点击另一张图片附件旁的 "Make cover" 按钮。

预期:
1. 新图片替换原有封面。
2. 卡片详情和列表视图同步更新为新封面。

### 对非图片附件设置封面 [边界]
步骤:
1. 在 Attachments 区域找到非图片类型的附件（如 .pdf, .txt, .zip 等）。
2. 查看该附件旁是否有 "Make cover" 按钮。

预期:
1. 非图片附件旁不显示 "Make cover" 按钮，或按钮呈禁用状态。
2. 无法将非图片附件设为封面。

### 将图片附件设为封面 [正向] （来自 case_prospector）
步骤:
1. 打开卡片详情视图
2. 在 Description 区找到图片附件
3. 点击附件旁的 "Set Cover" 按钮

预期:
1. 该图片被设为封面，卡片在看板视图中显示封面缩略图
2. 该附件旁按钮变为 "Remove Cover"

### 切换封面到另一张图片 [替代]
步骤:
1. 确保卡片已有一张图片设为封面
2. 找到另一张图片附件
3. 点击其旁的 "Set Cover"

预期:
1. 新图片成为封面，原图片的按钮变回 "Set Cover"
2. 看板视图中卡片封面更新为新图片

### 尝试将非图片文件设为封面 [边界]
步骤:
1. 上传一个非图片文件（如 .txt 或 .pdf）
2. 查看其操作按钮

预期:
1. 该附件旁不显示 "Set Cover" 按钮
2. 只有图片附件支持设为封面

### 设置超大图片为封面 [边界]
步骤:
1. 上传一张超大分辨率图片（如 10MB+ 或 8K 分辨率）
2. 点击 "Set Cover"

预期:
1. 系统成功设置封面，或提示图片尺寸过大并拒绝
2. 若成功设置，看板视图中的缩略图应正常显示

## 来源依据
- `docs/For_Users/card.md#Card options`: "If the attachment is an image, you can use it as a cover that will appear in the list view. To do this, click on `Make cover` button near the desired image."
- `docs/For_Users/card.md#Attachments`: "Clicking on `Set Cover` will set selected image as cover of the card. If the item is already cover, button label will change to `Remove Cover` and you can change cover or completely remove it."
- `依据通用经验`: 通常仅图片文件支持设为封面，非图片文件无此选项

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 将图片附件设为卡片封面_正向 | for_users | 用户已登录且已进入某看板视图；当前卡片详情已打开；卡片已存在至少一个图片附件。 用户已登录，已进入卡片详情视图，且卡片中已存在至少一个图片附件 | 1. 在卡片详情 Attachments 区域，找到图片附件。<br>2. 点击该图片附件旁的 "Make cover" 按钮。<br>1. 在已设置封面的卡片中，点击另一张图片附件旁的 "Make cover" 按钮。<br>1. 打开卡片详情视图<br>2. 在 Description 区找到图片附件<br>3. 点击附件旁的 "Set Cover" 按钮<br>1. 确保卡片已有一张图片设为封面<br>2. 找到另一张图片附件<br>3. 点击其旁的 "Set Cover" | 1. 图片被设为卡片封面，在卡片详情顶部或指定区域显示该图片。<br>2. 看板列表视图中的该卡片显示为封面图片缩略图。<br>3. 若此前已有封面，新图片替换旧封面。<br>1. 新图片替换原有封面。<br>2. 卡片详情和列表视图同步更新为新封面。<br>1. 该图片被设为封面，卡片在看板视图中显示封面缩略图<br>2. 该附件旁按钮变为 "Remove Cover"<br>1. 新图片成为封面，原图片的按钮变回 "Set Cover"<br>2. 看板视图中卡片封面更新为新图片 | `docs/For_Users/card.md#Card options`: "If the attachment is an image, you can use it as a cover that will appear in the list view. To do this, click on `Make cover` button near the desired image."<br>`docs/For_Users/card.md#Attachments`: "Clicking on `Set Cover` will set selected image as cover of the card. If the item is already cover, button label will change to `Remove Cover` and you can change cover or completely remove it."<br>`依据通用经验`: 通常仅图片文件支持设为封面，非图片文件无此选项 |
| 将图片附件设为卡片封面_反向 | for_users | 用户已登录且已进入某看板视图；当前卡片详情已打开；卡片已存在至少一个图片附件。 用户已登录，已进入卡片详情视图，且卡片中已存在至少一个图片附件 | 1. 在 Attachments 区域找到非图片类型的附件（如 .pdf, .txt, .zip 等）。<br>2. 查看该附件旁是否有 "Make cover" 按钮。<br>1. 上传一个非图片文件（如 .txt 或 .pdf）<br>2. 查看其操作按钮<br>1. 上传一张超大分辨率图片（如 10MB+ 或 8K 分辨率）<br>2. 点击 "Set Cover" | 1. 非图片附件旁不显示 "Make cover" 按钮，或按钮呈禁用状态。<br>2. 无法将非图片附件设为封面。<br>1. 该附件旁不显示 "Set Cover" 按钮<br>2. 只有图片附件支持设为封面<br>1. 系统成功设置封面，或提示图片尺寸过大并拒绝<br>2. 若成功设置，看板视图中的缩略图应正常显示 | `docs/For_Users/card.md#Card options`: "If the attachment is an image, you can use it as a cover that will appear in the list view. To do this, click on `Make cover` button near the desired image."<br>`docs/For_Users/card.md#Attachments`: "Clicking on `Set Cover` will set selected image as cover of the card. If the item is already cover, button label will change to `Remove Cover` and you can change cover or completely remove it."<br>`依据通用经验`: 通常仅图片文件支持设为封面，非图片文件无此选项 |
