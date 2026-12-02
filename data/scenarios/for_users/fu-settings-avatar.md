# 上传头像
by: case_designer, case_prospector
功能点编码: fu-settings-avatar

## 关联功能
- 编码: fu-settings-avatar
- 模块: For Users
- 依赖前置功能点: fc-account-local-login

## 前置条件
用户已登录，且当前处于 Settings 页面的 Profile 板块。
用户已登录，位于 Settings > Profile 页面

## 用例列表

### 上传有效图片作为头像 [正向]
步骤:
1. 在 Profile 页面中，点击头像旁的 Edit 按钮。
2. 在文件选择器中选择一个 JPG/PNG 格式的图片文件（大小在系统限制内）。
3. 确认上传。

预期:
1. 头像预览更新为新选择的图片。
2. 点击 Save 保存后，头像在顶部导航栏、侧边栏等处同步更新。

### 上传后未点击 Save 退出页面 [边界]
步骤:
1. 选择图片文件后，直接刷新页面或切换到其他设置标签页。

预期:
1. 头像未实际保存，恢复为之前的头像。

### 上传超出大小限制的文件 [边界]
步骤:
1. 尝试上传一个超过系统限制（例如：大于 5MB）的图片文件。

预期:
1. 系统拒绝上传，弹出文件过大提示。

### 上传不支持的文件格式 [边界]
步骤:
1. 尝试上传 PDF、TXT 或其他非图片格式的文件。

预期:
1. 系统拒绝上传或提示仅支持图片格式。

### 未登录用户尝试上传头像 [负向]
步骤:
1. 未登录用户尝试直接访问 /settings/profile 并上传头像。

预期:
1. 系统重定向到登录页面。

### 选择图片文件上传头像 [正向]
步骤:
1. 在 Profile 页面，点击头像旁的 "Edit" 按钮
2. 在文件选择器中选择一张图片文件（如 .jpg, .png）
3. 确认上传

预期:
1. 打开系统文件选择器
2. 图片文件被选中
3. 头像预览更新为新上传的图片

### 上传超大文件 [边界]
步骤:
1. 选择一个超过 5MB 的大图片文件
2. 尝试上传

预期:
1. 系统可能拒绝或显示文件过大提示

### 上传非图片文件 [负向]
步骤:
1. 选择一个非图片文件（如 .txt, .pdf）
2. 尝试上传

预期:
1. 文件选择器可能过滤掉非图片文件，或上传后系统拒绝并提示仅支持图片格式

## 来源依据
- `docs/For_Users/settings.md#Profile`: "In the profile settings you can add an avatar (from the disc), change your displayed name and add additional informations such as phone and organization name. Remember to click on the `Save` button!"
- `依据通用经验`: 文件大小限制、格式限制、未保存退出、未登录访问。
- `docs/For_Users/settings.md#Profile`: "Click the Edit button next to the profile picture to upload a new avatar"
- `依据实测观察`: Profile 页面显示用户头像和 Edit 按钮

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 上传头像_正向 | for_users | 用户已登录，且当前处于 Settings 页面的 Profile 板块。 用户已登录，位于 Settings ＞ Profile 页面 | 1. 在 Profile 页面中，点击头像旁的 Edit 按钮。<br>2. 在文件选择器中选择一个 JPG/PNG 格式的图片文件（大小在系统限制内）。<br>3. 确认上传。<br>1. 在 Profile 页面，点击头像旁的 "Edit" 按钮<br>2. 在文件选择器中选择一张图片文件（如 .jpg, .png）<br>3. 确认上传 | 1. 头像预览更新为新选择的图片。<br>2. 点击 Save 保存后，头像在顶部导航栏、侧边栏等处同步更新。<br>1. 打开系统文件选择器<br>2. 图片文件被选中<br>3. 头像预览更新为新上传的图片 | `docs/For_Users/settings.md#Profile`: "In the profile settings you can add an avatar (from the disc), change your displayed name and add additional informations such as phone and organization name. Remember to click on the `Save` button!"<br>`docs/For_Users/settings.md#Profile`: "Click the Edit button next to the profile picture to upload a new avatar"<br>`依据通用经验`: 文件大小限制、格式限制、未保存退出、未登录访问。 |
| 上传头像_反向 | for_users | 用户已登录，且当前处于 Settings 页面的 Profile 板块。 用户已登录，位于 Settings ＞ Profile 页面 | 1. 选择图片文件后，直接刷新页面或切换到其他设置标签页。<br>1. 尝试上传一个超过系统限制（例如：大于 5MB）的图片文件。<br>1. 尝试上传 PDF、TXT 或其他非图片格式的文件。<br>1. 未登录用户尝试直接访问 /settings/profile 并上传头像。<br>1. 选择一个超过 5MB 的大图片文件<br>2. 尝试上传<br>1. 选择一个非图片文件（如 .txt, .pdf）<br>2. 尝试上传 | 1. 头像未实际保存，恢复为之前的头像。<br>1. 系统拒绝上传，弹出文件过大提示。<br>1. 系统拒绝上传或提示仅支持图片格式。<br>1. 系统重定向到登录页面。<br>1. 系统可能拒绝或显示文件过大提示<br>1. 文件选择器可能过滤掉非图片文件，或上传后系统拒绝并提示仅支持图片格式 | `docs/For_Users/settings.md#Profile`: "In the profile settings you can add an avatar (from the disc), change your displayed name and add additional informations such as phone and organization name. Remember to click on the `Save` button!"<br>`docs/For_Users/settings.md#Profile`: "Click the Edit button next to the profile picture to upload a new avatar"<br>`依据通用经验`: 文件大小限制、格式限制、未保存退出、未登录访问。 |
