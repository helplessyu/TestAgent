# 编辑现有标签
by: case_designer, case_prospector
功能点编码: fu-card-edit-label

## 关联功能
- 编码: fu-card-edit-label
- 模块: For Users
- 依赖前置功能点: fc-board-view, fu-list-create, fc-card-open-detail

## 前置条件
用户已登录并进入看板视图，卡片详情已打开，项目中已存在至少一个标签。
用户已登录，已进入看板并存在卡片，看板中存在标签

## 用例列表

### 编辑标签名称 [正向]
步骤:
1. 打开卡片详情视图
2. 在右侧 Labels 区点击 "+" 图标
3. 找到要编辑的标签，点击其旁边的 pencil（编辑）图标
4. 修改标签名称
5. 确认保存

预期:
1. 卡片详情打开
2. 标签选择器弹出
3. 编辑模式打开
4. 新名称被输入
5. 标签名称在所有使用该标签的卡片中更新

### 编辑标签颜色 [替代]
步骤:
1. 打开卡片详情，进入 Labels 区
2. 点击标签旁的 pencil 图标
3. 选择新的颜色
4. 确认保存

预期:
1. 标签选择器弹出
2. 进入编辑模式
3. 新颜色被选中
4. 标签颜色在所有使用该标签的卡片中更新

### 标签名称为空 [边界]
步骤:
1. 进入标签编辑模式
2. 清空标签名称
3. 尝试保存

预期:
1. 进入编辑模式
2. 名称为空
3. 系统提示标签名称不能为空，保存失败

### 标签名称重复 [边界]
步骤:
1. 进入标签编辑模式
2. 输入另一个已存在的标签名称
3. 尝试保存

预期:
1. 进入编辑模式
2. 名称被输入
3. 系统提示标签名称已存在，保存失败或合并标签

### 无权限编辑标签 [负向]
步骤:
1. 以无编辑权限的用户登录
2. 打开卡片详情，进入 Labels 区
3. 查看标签编辑选项

预期:
1. 登录成功
2. 卡片详情打开
3. 标签旁不显示 pencil 编辑图标，或点击后提示无权限

### 编辑现有标签 [正向]
步骤:
1. 执行 编辑现有标签 操作

预期:
1. 编辑现有标签 成功完成

### 取消编辑 [替代]
步骤:
1. 进入编辑状态
2. 修改内容
3. 点击取消

预期:
1. 编辑状态退出
2. 内容保持原样

### 空内容保存 [边界]
步骤:
1. 清空所有内容
2. 点击保存

预期:
1. 提示内容不能为空或自动恢复默认值

### 超长内容 [边界]
步骤:
1. 输入超过限制长度的内容
2. 点击保存

预期:
1. 内容被截断或提示超出限制

## 来源依据
- `docs/For_Users/card.md#Card options`: "You can also manage your labels here: create new labels (click on `Create new label`) or editing existing ones (click on the `pencil` icon)."
- `docs/For_Users/card.md#Card options`: 功能点来源

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 编辑现有标签_正向 | for_users | 用户已登录并进入看板视图，卡片详情已打开，项目中已存在至少一个标签。 用户已登录，已进入看板并存在卡片，看板中存在标签 | 1. 打开卡片详情视图<br>2. 在右侧 Labels 区点击 "+" 图标<br>3. 找到要编辑的标签，点击其旁边的 pencil（编辑）图标<br>4. 修改标签名称<br>5. 确认保存<br>1. 打开卡片详情，进入 Labels 区<br>2. 点击标签旁的 pencil 图标<br>3. 选择新的颜色<br>4. 确认保存<br>1. 执行 编辑现有标签 操作<br>1. 进入编辑状态<br>2. 修改内容<br>3. 点击取消 | 1. 卡片详情打开<br>2. 标签选择器弹出<br>3. 编辑模式打开<br>4. 新名称被输入<br>5. 标签名称在所有使用该标签的卡片中更新<br>1. 标签选择器弹出<br>2. 进入编辑模式<br>3. 新颜色被选中<br>4. 标签颜色在所有使用该标签的卡片中更新<br>1. 编辑现有标签 成功完成<br>1. 编辑状态退出<br>2. 内容保持原样 | `docs/For_Users/card.md#Card options`: "You can also manage your labels here: create new labels (click on `Create new label`) or editing existing ones (click on the `pencil` icon)."<br>`docs/For_Users/card.md#Card options`: 功能点来源 |
| 编辑现有标签_反向 | for_users | 用户已登录并进入看板视图，卡片详情已打开，项目中已存在至少一个标签。 用户已登录，已进入看板并存在卡片，看板中存在标签 | 1. 进入标签编辑模式<br>2. 清空标签名称<br>3. 尝试保存<br>1. 进入标签编辑模式<br>2. 输入另一个已存在的标签名称<br>3. 尝试保存<br>1. 以无编辑权限的用户登录<br>2. 打开卡片详情，进入 Labels 区<br>3. 查看标签编辑选项<br>1. 清空所有内容<br>2. 点击保存<br>1. 输入超过限制长度的内容<br>2. 点击保存 | 1. 进入编辑模式<br>2. 名称为空<br>3. 系统提示标签名称不能为空，保存失败<br>1. 进入编辑模式<br>2. 名称被输入<br>3. 系统提示标签名称已存在，保存失败或合并标签<br>1. 登录成功<br>2. 卡片详情打开<br>3. 标签旁不显示 pencil 编辑图标，或点击后提示无权限<br>1. 提示内容不能为空或自动恢复默认值<br>1. 内容被截断或提示超出限制 | `docs/For_Users/card.md#Card options`: "You can also manage your labels here: create new labels (click on `Create new label`) or editing existing ones (click on the `pencil` icon)."<br>`docs/For_Users/card.md#Card options`: 功能点来源 |
