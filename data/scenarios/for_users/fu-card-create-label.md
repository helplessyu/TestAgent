# 创建新标签
by: case_designer, case_prospector
功能点编码: fu-card-create-label

## 关联功能
- 编码: fu-card-create-label
- 模块: For Users
- 依赖前置功能点: fc-board-view, fu-list-create, fc-card-open-detail

## 前置条件
用户已登录并进入看板视图，卡片详情已打开。
用户已登录，已进入看板并存在卡片，看板中存在标签

## 用例列表

### 创建新标签并添加到卡片 [正向]
步骤:
1. 打开卡片详情视图
2. 在右侧 Labels 区点击 "+" 图标
3. 在标签选择器中点击 "Create new label"
4. 输入标签名称
5. 选择标签颜色
6. 点击保存或确认

预期:
1. 卡片详情打开
2. 标签选择器弹出
3. 创建标签的表单出现
4. 名称被输入
5. 颜色被选中
6. 新标签被创建并自动添加到当前卡片，标签显示在 Labels 区

### 创建标签时选择不同颜色 [替代]
步骤:
1. 打开卡片详情，进入 Labels 区
2. 点击 "Create new label"
3. 输入名称后切换多种颜色选择
4. 确认创建

预期:
1. 卡片详情打开
2. 表单出现
3. 不同颜色被预览
4. 标签以选中的颜色创建并添加到卡片

### 标签名称为空 [边界]
步骤:
1. 进入 Labels 区，点击 "Create new label"
2. 不输入名称，直接选择颜色
3. 尝试确认创建

预期:
1. 表单出现
2. 颜色被选中
3. 系统提示标签名称不能为空，创建失败

### 标签名称重复 [边界]
步骤:
1. 进入 Labels 区，点击 "Create new label"
2. 输入一个已存在的标签名称
3. 选择颜色并确认

预期:
1. 表单出现
2. 名称被输入
3. 系统提示标签名称已存在，或创建成功但名称重复

### 无权限创建标签 [负向]
步骤:
1. 以无编辑权限的用户登录
2. 打开卡片详情
3. 查看 Labels 区

预期:
1. 登录成功
2. 卡片详情打开
3. Labels 区不显示 "Create new label" 选项，或点击后提示无权限

### 创建新标签 [正向]
步骤:
1. 执行 创建新标签 操作

预期:
1. 创建新标签 成功完成

### 快捷创建 [替代]
步骤:
1. 使用快捷键或快捷入口创建

预期:
1. 创建成功

### 重复创建同名 [边界]
步骤:
1. 创建与现有项同名的新项

预期:
1. 系统允许或提示已存在

### 必填项缺失 [负向]
步骤:
1. 留空必填字段
2. 点击保存

预期:
1. 提示必填项不能为空

## 来源依据
- `docs/For_Users/card.md#Card options`: "Labels: Click on the plus icon to add labels to your card. Tick symbol indicates whether or not the label is used. You can also manage your labels here: create new labels (click on `Create new label`) or editing existing ones (click on the `pencil` icon)."
- `docs/For_Users/card.md#Card options`: 功能点来源

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 创建新标签_正向 | for_users | 用户已登录并进入看板视图，卡片详情已打开。 用户已登录，已进入看板并存在卡片，看板中存在标签 | 1. 打开卡片详情视图<br>2. 在右侧 Labels 区点击 "+" 图标<br>3. 在标签选择器中点击 "Create new label"<br>4. 输入标签名称<br>5. 选择标签颜色<br>6. 点击保存或确认<br>1. 打开卡片详情，进入 Labels 区<br>2. 点击 "Create new label"<br>3. 输入名称后切换多种颜色选择<br>4. 确认创建<br>1. 执行 创建新标签 操作<br>1. 使用快捷键或快捷入口创建 | 1. 卡片详情打开<br>2. 标签选择器弹出<br>3. 创建标签的表单出现<br>4. 名称被输入<br>5. 颜色被选中<br>6. 新标签被创建并自动添加到当前卡片，标签显示在 Labels 区<br>1. 卡片详情打开<br>2. 表单出现<br>3. 不同颜色被预览<br>4. 标签以选中的颜色创建并添加到卡片<br>1. 创建新标签 成功完成<br>1. 创建成功 | `docs/For_Users/card.md#Card options`: "Labels: Click on the plus icon to add labels to your card. Tick symbol indicates whether or not the label is used. You can also manage your labels here: create new labels (click on `Create new label`) or editing existing ones (click on the `pencil` icon)."<br>`docs/For_Users/card.md#Card options`: 功能点来源 |
| 创建新标签_反向 | for_users | 用户已登录并进入看板视图，卡片详情已打开。 用户已登录，已进入看板并存在卡片，看板中存在标签 | 1. 进入 Labels 区，点击 "Create new label"<br>2. 不输入名称，直接选择颜色<br>3. 尝试确认创建<br>1. 进入 Labels 区，点击 "Create new label"<br>2. 输入一个已存在的标签名称<br>3. 选择颜色并确认<br>1. 以无编辑权限的用户登录<br>2. 打开卡片详情<br>3. 查看 Labels 区<br>1. 创建与现有项同名的新项<br>1. 留空必填字段<br>2. 点击保存 | 1. 表单出现<br>2. 颜色被选中<br>3. 系统提示标签名称不能为空，创建失败<br>1. 表单出现<br>2. 名称被输入<br>3. 系统提示标签名称已存在，或创建成功但名称重复<br>1. 登录成功<br>2. 卡片详情打开<br>3. Labels 区不显示 "Create new label" 选项，或点击后提示无权限<br>1. 系统允许或提示已存在<br>1. 提示必填项不能为空 | `docs/For_Users/card.md#Card options`: "Labels: Click on the plus icon to add labels to your card. Tick symbol indicates whether or not the label is used. You can also manage your labels here: create new labels (click on `Create new label`) or editing existing ones (click on the `pencil` icon)."<br>`docs/For_Users/card.md#Card options`: 功能点来源 |
