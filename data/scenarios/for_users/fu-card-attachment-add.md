# 添加附件（粘贴/拖放/文件选择）
by: case_designer, case_prospector
功能点编码: fu-card-attachment-add

## 关联功能
- 编码: fu-card-attachment-add
- 模块: For Users
- 依赖前置功能点: fc-board-view, fu-list-create, fc-card-open-detail

## 前置条件
用户已登录且已进入某看板视图；当前卡片详情已打开；系统支持附件上传功能。
用户已登录，且已进入卡片详情视图

## 用例列表

### 通过粘贴添加附件 [正向]
步骤:
1. 在卡片详情视图打开状态下，从其他应用复制文件或图片到剪贴板。
2. 在卡片详情中按下 `Ctrl` + `V` 粘贴。
3. 等待上传完成。

预期:
1. 系统检测到剪贴板内容，自动开始上传。
2. 上传完成后，Attachments 区域显示新附件（文件名、缩略图）。
3. 若为图片，可选择设为封面。

### 通过拖放添加附件 [替代]
步骤:
1. 从本地文件管理器选中一个或多个文件。
2. 拖动文件到卡片详情中的 Attachments 区域。
3. 释放鼠标，等待上传完成。

预期:
1. 拖放区域高亮显示，提示可释放文件。
2. 文件开始上传，完成后在 Attachments 区域显示。

### 通过文件选择器添加附件 [替代]
步骤:
1. 在卡片详情 Attachments 区域，点击 "Add attachment" 按钮。
2. 在弹出的系统文件选择器中，选择一个或多个文件。
3. 点击打开/确认，等待上传完成。

预期:
1. 弹出系统文件选择器。
2. 选中的文件开始上传，完成后在 Attachments 区域显示。

### 添加超大文件 [边界]
步骤:
1. 尝试通过上述任一方式上传超出系统大小限制的文件（如超过 100MB）。

预期:
1. 系统在前端或后端拦截，提示文件过大，拒绝上传。
2. Attachments 区域不显示该文件。

### 添加不支持的文件格式 [负向]
步骤:
1. 尝试上传系统不支持的文件类型（如 .exe, .bat, 系统脚本等，依系统限制而定）。

预期:
1. 系统提示文件类型不受支持，拒绝上传。
2. 或文件虽上传但无法预览，仅可下载。

### 上传本地文件作为附件 [正向]
步骤:
1. 打开卡片详情视图
2. 在 Description 区域旁点击 "Add Attachment"
3. 在文件选择器中选择一个有效文件（如 .txt, .jpg, .pdf）
4. 确认上传

预期:
1. 文件上传成功，Description 区显示文件名称
2. 点击文件名可下载或查看该附件
3. 文件旁显示删除按钮

### 通过链接添加附件 [替代]
步骤:
1. 打开卡片详情视图
2. 在 "Attachments" 部分点击添加链接按钮
3. 输入有效 URL（如 https://example.com/file.pdf）
4. 点击 Add Link

预期:
1. 链接作为附件显示在卡片中
2. 点击链接可跳转到目标地址

### 上传超过大小限制的文件 [边界]
步骤:
1. 点击 Add Attachment
2. 选择一个超过系统限制大小的文件（如 100MB+）

预期:
1. 系统拒绝上传，提示文件大小超出限制

### 上传不支持的文件格式 [边界]
步骤:
1. 点击 Add Attachment
2. 选择系统不支持的文件类型（如 .exe 或脚本文件）

预期:
1. 系统拒绝上传，提示文件类型不支持

### 上传空文件 [负向]
步骤:
1. 点击 Add Attachment
2. 选择一个大小为 0 字节的空文件

预期:
1. 系统拒绝上传或提示文件无效

## 来源依据
- `docs/For_Users/card.md#Card options`: "Here you can add attachments to your card by either `Ctrl` + `V`, dropping them on the card or clicking on `Add attachment` field and selecting from the disc."
- `docs/For_Users/card.md#Attachments`: "There are two ways to add attachments: from URL and uploading from local disc. Attachments section can be found in a card details view, below Description section. Click on `+ Add attachment` to expand the menu. URL can be added by pasting it to the text input field and clicking `Add` button. Files can be uploaded by clicking `Upload` button and selecting files from file picker."
- `依据实测观察`: 点击 Add Attachment 触发文件选择器；Description 区显示已上传文件的下载链接和删除按钮

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 添加附件（粘贴/拖放/文件选择）_正向 | for_users | 用户已登录且已进入某看板视图；当前卡片详情已打开；系统支持附件上传功能。 用户已登录，且已进入卡片详情视图 | 1. 在卡片详情视图打开状态下，从其他应用复制文件或图片到剪贴板。<br>2. 在卡片详情中按下 `Ctrl` + `V` 粘贴。<br>3. 等待上传完成。<br>1. 从本地文件管理器选中一个或多个文件。<br>2. 拖动文件到卡片详情中的 Attachments 区域。<br>3. 释放鼠标，等待上传完成。<br>1. 在卡片详情 Attachments 区域，点击 "Add attachment" 按钮。<br>2. 在弹出的系统文件选择器中，选择一个或多个文件。<br>3. 点击打开/确认，等待上传完成。<br>1. 打开卡片详情视图<br>2. 在 Description 区域旁点击 "Add Attachment"<br>3. 在文件选择器中选择一个有效文件（如 .txt, .jpg, .pdf）<br>4. 确认上传<br>1. 打开卡片详情视图<br>2. 在 "Attachments" 部分点击添加链接按钮<br>3. 输入有效 URL（如 https://example.com/file.pdf）<br>4. 点击 Add Link | 1. 系统检测到剪贴板内容，自动开始上传。<br>2. 上传完成后，Attachments 区域显示新附件（文件名、缩略图）。<br>3. 若为图片，可选择设为封面。<br>1. 拖放区域高亮显示，提示可释放文件。<br>2. 文件开始上传，完成后在 Attachments 区域显示。<br>1. 弹出系统文件选择器。<br>2. 选中的文件开始上传，完成后在 Attachments 区域显示。<br>1. 文件上传成功，Description 区显示文件名称<br>2. 点击文件名可下载或查看该附件<br>3. 文件旁显示删除按钮<br>1. 链接作为附件显示在卡片中<br>2. 点击链接可跳转到目标地址 | `docs/For_Users/card.md#Card options`: "Here you can add attachments to your card by either `Ctrl` + `V`, dropping them on the card or clicking on `Add attachment` field and selecting from the disc."<br>`docs/For_Users/card.md#Attachments`: "There are two ways to add attachments: from URL and uploading from local disc. Attachments section can be found in a card details view, below Description section. Click on `+ Add attachment` to expand the menu. URL can be added by pasting it to the text input field and clicking `Add` button. Files can be uploaded by clicking `Upload` button and selecting files from file picker." |
| 添加附件（粘贴/拖放/文件选择）_反向 | for_users | 用户已登录且已进入某看板视图；当前卡片详情已打开；系统支持附件上传功能。 用户已登录，且已进入卡片详情视图 | 1. 尝试通过上述任一方式上传超出系统大小限制的文件（如超过 100MB）。<br>1. 尝试上传系统不支持的文件类型（如 .exe, .bat, 系统脚本等，依系统限制而定）。<br>1. 点击 Add Attachment<br>2. 选择一个超过系统限制大小的文件（如 100MB+）<br>1. 点击 Add Attachment<br>2. 选择系统不支持的文件类型（如 .exe 或脚本文件）<br>1. 点击 Add Attachment<br>2. 选择一个大小为 0 字节的空文件 | 1. 系统在前端或后端拦截，提示文件过大，拒绝上传。<br>2. Attachments 区域不显示该文件。<br>1. 系统提示文件类型不受支持，拒绝上传。<br>2. 或文件虽上传但无法预览，仅可下载。<br>1. 系统拒绝上传，提示文件大小超出限制<br>1. 系统拒绝上传，提示文件类型不支持<br>1. 系统拒绝上传或提示文件无效 | `docs/For_Users/card.md#Card options`: "Here you can add attachments to your card by either `Ctrl` + `V`, dropping them on the card or clicking on `Add attachment` field and selecting from the disc."<br>`docs/For_Users/card.md#Attachments`: "There are two ways to add attachments: from URL and uploading from local disc. Attachments section can be found in a card details view, below Description section. Click on `+ Add attachment` to expand the menu. URL can be added by pasting it to the text input field and clicking `Add` button. Files can be uploaded by clicking `Upload` button and selecting files from file picker." |
