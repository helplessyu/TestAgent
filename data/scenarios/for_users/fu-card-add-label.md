# 为卡片添加/移除标签
by: case_designer, case_prospector
功能点编码: fu-card-add-label

## 关联功能
- 编码: fu-card-add-label
- 模块: For Users
- 依赖前置功能点: fc-board-view, fu-list-create, fc-card-open-detail

## 前置条件
用户已登录且已进入某看板视图；看板内已创建至少一个标签；当前卡片详情已打开。
用户已登录，已进入看板，且存在至少一张卡片

## 用例列表

### 为卡片添加已有标签 [正向]
步骤:
1. 在卡片详情视图右侧 Labels 区域，点击 "+" 或 "Add Label" 按钮。
2. 在弹出的标签列表中，点击某一标签名称或复选框。
3. 观察卡片标签变化。

预期:
1. 弹出当前看板下所有已创建的标签列表。
2. 勾选后标签立即关联到当前卡片，卡片详情中该标签名称/颜色显示在 Labels 区域。
3. 关闭卡片详情后，在看板列表视图中的卡片上也能看到该标签颜色标记。

### 移除已添加的标签 [替代]
步骤:
1. 在卡片详情 Labels 区域，点击已添加标签旁的移除按钮（如叉号或再次点击取消勾选）。
2. 观察卡片标签变化。

预期:
1. 标签从当前卡片移除。
2. 卡片详情和列表视图中的标签显示同步消失。

### 批量添加多个标签 [边界]
步骤:
1. 打开标签列表。
2. 同时勾选多个标签。
3. 关闭标签列表面板。

预期:
1. 多个标签同时关联到卡片，Labels 区域显示所有已添加的标签。
2. 列表视图中的卡片展示多个标签颜色。

### 为已添加所有标签的卡片继续添加标签 [负向]
步骤:
1. 进入标签列表。
2. 查看未勾选的标签数量。

预期:
1. 若所有标签已添加，列表中所有标签均为勾选状态，无未勾选项。
2. 无法重复添加同一标签。

### 为卡片添加现有标签 [正向]
步骤:
1. 在看板中悬停卡片，点击 "Edit Card" 按钮打开上下文菜单
2. 选择 "Edit Labels"
3. 在 Labels 弹窗中点击已有标签（如 Bug）
4. 点击 Back 关闭弹窗

预期:
1. 卡片上显示该标签的色块和名称
2. 再次进入 Labels 弹窗，该标签显示为选中状态

### 创建新标签并添加到卡片 [正向]
步骤:
1. 打开卡片的 Labels 弹窗
2. 点击 "Create new label"
3. 输入标签名称（如 "Urgent"）
4. 从预设颜色中选择一个颜色
5. 点击 "Create label"
6. 新标签自动出现在列表中，点击选中它

预期:
1. 新标签创建成功并显示在列表中
2. 卡片上显示新标签的色块和名称

### 在卡片详情中添加标签 [替代]
步骤:
1. 点击卡片标题打开卡片详情视图
2. 在右侧 Labels 区域点击 "Add Label"
3. 选择或创建标签

预期:
1. 标签成功添加到卡片
2. 卡片详情和看板视图均显示该标签

### 取消已添加的标签 [替代]
步骤:
1. 打开 Labels 弹窗
2. 点击已选中的标签取消选中

预期:
1. 卡片上不再显示该标签

### 创建无名称标签 [边界]
步骤:
1. 打开 Create Label 弹窗
2. 不输入名称直接点击 Create label

预期:
1. 系统阻止创建，提示标签名称不能为空

### 创建超长名称标签 [边界]
步骤:
1. 打开 Create Label 弹窗
2. 输入超过系统限制长度的名称（如 100 个字符）
3. 点击 Create label

预期:
1. 系统阻止创建或截断名称，提示长度超限

## 来源依据
- `docs/For_Users/card.md#Card options`: "Click on the plus icon to add labels to your card. Tick symbol indicates whether or not the label is used."
- `docs/For_Users/card.md#Card options`: "Labels: Click on the plus icon to add labels to your card. Tick symbol indicates whether or not the label is used. You can also manage your labels here: create new labels (click on `Create new label`) or editing existing ones (click on the `pencil` icon)."
- `依据实测观察`: Labels 弹窗支持搜索/创建；Create Label 包含名称输入框和大量预设颜色；点击标签可切换选中/取消选中

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 为卡片添加/移除标签_正向 | for_users | 用户已登录且已进入某看板视图；看板内已创建至少一个标签；当前卡片详情已打开。 用户已登录，已进入看板，且存在至少一张卡片 | 1. 在卡片详情视图右侧 Labels 区域，点击 "+" 或 "Add Label" 按钮。<br>2. 在弹出的标签列表中，点击某一标签名称或复选框。<br>3. 观察卡片标签变化。<br>1. 在卡片详情 Labels 区域，点击已添加标签旁的移除按钮（如叉号或再次点击取消勾选）。<br>2. 观察卡片标签变化。<br>1. 在看板中悬停卡片，点击 "Edit Card" 按钮打开上下文菜单<br>2. 选择 "Edit Labels"<br>3. 在 Labels 弹窗中点击已有标签（如 Bug）<br>4. 点击 Back 关闭弹窗<br>1. 打开卡片的 Labels 弹窗<br>2. 点击 "Create new label"<br>3. 输入标签名称（如 "Urgent"）<br>4. 从预设颜色中选择一个颜色<br>5. 点击 "Create label"<br>6. 新标签自动出现在列表中，点击选中它<br>1. 点击卡片标题打开卡片详情视图<br>2. 在右侧 Labels 区域点击 "Add Label"<br>3. 选择或创建标签<br>1. 打开 Labels 弹窗<br>2. 点击已选中的标签取消选中 | 1. 弹出当前看板下所有已创建的标签列表。<br>2. 勾选后标签立即关联到当前卡片，卡片详情中该标签名称/颜色显示在 Labels 区域。<br>3. 关闭卡片详情后，在看板列表视图中的卡片上也能看到该标签颜色标记。<br>1. 标签从当前卡片移除。<br>2. 卡片详情和列表视图中的标签显示同步消失。<br>1. 卡片上显示该标签的色块和名称<br>2. 再次进入 Labels 弹窗，该标签显示为选中状态<br>1. 新标签创建成功并显示在列表中<br>2. 卡片上显示新标签的色块和名称<br>1. 标签成功添加到卡片<br>2. 卡片详情和看板视图均显示该标签<br>1. 卡片上不再显示该标签 | `docs/For_Users/card.md#Card options`: "Click on the plus icon to add labels to your card. Tick symbol indicates whether or not the label is used."<br>`docs/For_Users/card.md#Card options`: "Labels: Click on the plus icon to add labels to your card. Tick symbol indicates whether or not the label is used. You can also manage your labels here: create new labels (click on `Create new label`) or editing existing ones (click on the `pencil` icon)." |
| 为卡片添加/移除标签_反向 | for_users | 用户已登录且已进入某看板视图；看板内已创建至少一个标签；当前卡片详情已打开。 用户已登录，已进入看板，且存在至少一张卡片 | 1. 打开标签列表。<br>2. 同时勾选多个标签。<br>3. 关闭标签列表面板。<br>1. 进入标签列表。<br>2. 查看未勾选的标签数量。<br>1. 打开 Create Label 弹窗<br>2. 不输入名称直接点击 Create label<br>1. 打开 Create Label 弹窗<br>2. 输入超过系统限制长度的名称（如 100 个字符）<br>3. 点击 Create label | 1. 多个标签同时关联到卡片，Labels 区域显示所有已添加的标签。<br>2. 列表视图中的卡片展示多个标签颜色。<br>1. 若所有标签已添加，列表中所有标签均为勾选状态，无未勾选项。<br>2. 无法重复添加同一标签。<br>1. 系统阻止创建，提示标签名称不能为空<br>1. 系统阻止创建或截断名称，提示长度超限 | `docs/For_Users/card.md#Card options`: "Click on the plus icon to add labels to your card. Tick symbol indicates whether or not the label is used."<br>`docs/For_Users/card.md#Card options`: "Labels: Click on the plus icon to add labels to your card. Tick symbol indicates whether or not the label is used. You can also manage your labels here: create new labels (click on `Create new label`) or editing existing ones (click on the `pencil` icon)." |
