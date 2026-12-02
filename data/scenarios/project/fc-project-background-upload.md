# 上传自定义背景图
by: case_designer, case_prospector
功能点编码: fc-project-background-upload

## 关联功能
- 编码: fc-project-background-upload
- 模块: 项目管理
- 依赖前置功能点: fu-project-create, fc-account-local-login, fu-sidebar-nav

## 前置条件
1. 用户已成功登录且为目标项目管理员。
2. 目标项目已存在。
3. 本地设备中存有符合要求的图片文件（如 JPG、PNG）。
用户已登录且至少拥有一个可管理项目，并已进入该项目 Settings 页面。

## 用例列表

### 上传 JPG 格式背景图 [正向]
步骤:
1. 以管理员身份进入目标项目的 Project Settings 页。
2. 定位到 Background 区域。
3. 点击 Upload new image 按钮。
4. 在系统文件选择器中选择一个有效的 JPG 图片文件。
5. 确认上传。

预期:
1. 文件上传进度条正常显示（若支持）。
2. 上传成功后预览区显示所选图片。
3. 项目看板页背景立即更新为该图片。

### 上传 PNG 格式背景图 [替代]
步骤:
1. 进入项目设置 Background 区。
2. 点击 Upload new image。
3. 选择 PNG 图片文件并确认。

预期:
1. PNG 图片上传成功。
2. 背景图正常显示，透明通道处理正确（若适用）。

### 拖放图片至上传区域 [替代]
步骤:
1. 进入项目设置 Background 区。
2. 将本地图片文件拖放至 Upload new image 区域。
3. 释放鼠标完成上传。

预期:
1. 拖放操作触发上传流程。
2. 背景图更新为拖放的图片。

### 上传接近大小限制的图片 [边界]
步骤:
1. 准备一张接近系统规定大小上限的图片文件。
2. 进入项目设置 Background 区，点击 Upload new image。
3. 选择该文件并上传。

预期:
1. 上传成功完成，无中断。
2. 背景图正常加载显示，无压缩失真说明或提示。

### 上传非图片格式文件 [负向]
步骤:
1. 进入项目设置 Background 区，点击 Upload new image。
2. 在文件选择器中将过滤条件改为“所有文件”。
3. 选择一个 TXT 文本文件并尝试上传。

预期:
1. 系统拒绝上传，提示仅支持图片格式（如 JPG、PNG）。
2. 背景图未发生变更，保持原有设置。

### 上传超过大小限制的文件 [负向]
步骤:
1. 准备一张明显超出系统大小限制的图片文件。
2. 进入项目设置 Background 区，选择该文件上传。

预期:
1. 上传失败，系统提示文件过大或超出大小限制。
2. 背景图未发生变更。

### 非管理员用户尝试上传背景图 [负向]
步骤:
1. 以非管理员身份登录并访问目标项目设置页。
2. 定位到 Background 区域，尝试点击 Upload new image。

预期:
1. Upload new image 按钮未显示或为禁用状态。
2. 页面提示缺少管理员权限。

### 点击上传按钮触发文件选择器 [正向]
步骤:
1. 在项目 Settings 页面的 Background 区域，点击 "Upload new image" 按钮。

预期:
1. 浏览器弹出系统文件选择器（single 模式）。
2. 对话框允许用户选择本地图片文件。

### 选择有效图片文件上传 [正向]
步骤:
1. 在文件选择器中选择一张有效的图片文件（如 PNG/JPG）。
2. 确认选择。

预期:
1. 文件选择器关闭。
2. 背景图被上传并应用到项目背景。
3. "Remove background" 按钮出现（或保留）。

### 取消文件选择不入 [替代]
步骤:
1. 点击 "Upload new image" 按钮。
2. 在系统文件选择器中点击取消/关闭。

预期:
1. 文件选择器关闭。
2. 页面状态无变化，无上传请求发生。

### 上传非图片文件 [负向]
步骤:
1. 点击 "Upload new image" 按钮。
2. 尝试选择一个非图片文件（如 .txt 或 .exe）。

预期:
1. 系统文件选择器可能已过滤只显示图片类型；若未过滤，选择非图片文件后应被拒绝或报错。
2. 页面保持原背景不变。

### 上传超大文件 [边界]
步骤:
1. 点击 "Upload new image" 按钮。
2. 选择一个远超常规尺寸的图片文件（如 >10MB 或超高分辨率）。

预期:
1. 系统应在上传过程中或上传后提示文件过大错误。
2. 背景不会变更或恢复为原状态。

## 来源依据
- `docs/For_Users/project.md#Project`: "In addition, if you have administration rights to any of the projects, you can customize them in [project settings](./project-settings)."
- `依据通用经验`: 适用于文件上传格式校验、大小限制、权限控制等场景。
- `依据实测观察`: 点击 Upload new image 后触发 filechooser single 事件。
- `依据通用经验`: 非图片文件、超大文件属于典型异常边界。

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 上传自定义背景图_正向 | project | 1. 用户已成功登录且为目标项目管理员。 2. 目标项目已存在。 3. 本地设备中存有符合要求的图片文件（如 JPG、PNG）。 用户已登录且至少拥有一个可管理项目，并已进入该项目 Settings 页面。 | 1. 以管理员身份进入目标项目的 Project Settings 页。<br>2. 定位到 Background 区域。<br>3. 点击 Upload new image 按钮。<br>4. 在系统文件选择器中选择一个有效的 JPG 图片文件。<br>5. 确认上传。<br>1. 进入项目设置 Background 区。<br>2. 点击 Upload new image。<br>3. 选择 PNG 图片文件并确认。<br>1. 进入项目设置 Background 区。<br>2. 将本地图片文件拖放至 Upload new image 区域。<br>3. 释放鼠标完成上传。<br>1. 在项目 Settings 页面的 Background 区域，点击 "Upload new image" 按钮。<br>1. 在文件选择器中选择一张有效的图片文件（如 PNG/JPG）。<br>2. 确认选择。<br>1. 点击 "Upload new image" 按钮。<br>2. 在系统文件选择器中点击取消/关闭。 | 1. 文件上传进度条正常显示（若支持）。<br>2. 上传成功后预览区显示所选图片。<br>3. 项目看板页背景立即更新为该图片。<br>1. PNG 图片上传成功。<br>2. 背景图正常显示，透明通道处理正确（若适用）。<br>1. 拖放操作触发上传流程。<br>2. 背景图更新为拖放的图片。<br>1. 浏览器弹出系统文件选择器（single 模式）。<br>2. 对话框允许用户选择本地图片文件。<br>1. 文件选择器关闭。<br>2. 背景图被上传并应用到项目背景。<br>3. "Remove background" 按钮出现（或保留）。<br>1. 文件选择器关闭。<br>2. 页面状态无变化，无上传请求发生。 | `docs/For_Users/project.md#Project`: "In addition, if you have administration rights to any of the projects, you can customize them in [project settings](./project-settings)."<br>`依据通用经验`: 适用于文件上传格式校验、大小限制、权限控制等场景。<br>`依据通用经验`: 非图片文件、超大文件属于典型异常边界。 |
| 上传自定义背景图_反向 | project | 1. 用户已成功登录且为目标项目管理员。 2. 目标项目已存在。 3. 本地设备中存有符合要求的图片文件（如 JPG、PNG）。 用户已登录且至少拥有一个可管理项目，并已进入该项目 Settings 页面。 | 1. 准备一张接近系统规定大小上限的图片文件。<br>2. 进入项目设置 Background 区，点击 Upload new image。<br>3. 选择该文件并上传。<br>1. 进入项目设置 Background 区，点击 Upload new image。<br>2. 在文件选择器中将过滤条件改为“所有文件”。<br>3. 选择一个 TXT 文本文件并尝试上传。<br>1. 准备一张明显超出系统大小限制的图片文件。<br>2. 进入项目设置 Background 区，选择该文件上传。<br>1. 以非管理员身份登录并访问目标项目设置页。<br>2. 定位到 Background 区域，尝试点击 Upload new image。<br>1. 点击 "Upload new image" 按钮。<br>2. 尝试选择一个非图片文件（如 .txt 或 .exe）。<br>1. 点击 "Upload new image" 按钮。<br>2. 选择一个远超常规尺寸的图片文件（如 ＞10MB 或超高分辨率）。 | 1. 上传成功完成，无中断。<br>2. 背景图正常加载显示，无压缩失真说明或提示。<br>1. 系统拒绝上传，提示仅支持图片格式（如 JPG、PNG）。<br>2. 背景图未发生变更，保持原有设置。<br>1. 上传失败，系统提示文件过大或超出大小限制。<br>2. 背景图未发生变更。<br>1. Upload new image 按钮未显示或为禁用状态。<br>2. 页面提示缺少管理员权限。<br>1. 系统文件选择器可能已过滤只显示图片类型；若未过滤，选择非图片文件后应被拒绝或报错。<br>2. 页面保持原背景不变。<br>1. 系统应在上传过程中或上传后提示文件过大错误。<br>2. 背景不会变更或恢复为原状态。 | `docs/For_Users/project.md#Project`: "In addition, if you have administration rights to any of the projects, you can customize them in [project settings](./project-settings)."<br>`依据通用经验`: 适用于文件上传格式校验、大小限制、权限控制等场景。<br>`依据通用经验`: 非图片文件、超大文件属于典型异常边界。 |
