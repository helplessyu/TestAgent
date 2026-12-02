# 编辑卡片描述
by: case_designer, case_prospector
功能点编码: fu-card-description-edit

## 关联功能
- 编码: fu-card-description-edit
- 模块: For Users
- 依赖前置功能点: fc-board-view, fu-list-create, fc-card-open-detail

## 前置条件
用户已登录并进入看板视图，卡片详情已打开。
用户已登录，已进入看板并存在卡片

## 用例列表

### 编辑并保存描述 [正向]
步骤:
1. 打开卡片详情视图
2. 在 Description 区点击 "Edit Description" 或直接点击描述文本
3. 在 Markdown 编辑器中输入描述内容
4. 点击 "Save" 按钮保存

预期:
1. 卡片详情打开
2. 编辑器进入编辑模式
3. 内容被输入
4. 描述被保存，显示更新后的内容

### 使用 Ctrl+Enter 保存描述 [替代]
步骤:
1. 打开卡片详情，进入 Description 编辑模式
2. 输入描述内容
3. 按 Ctrl + Enter 组合键

预期:
1. 进入编辑模式
2. 内容被输入
3. 描述被保存，显示更新后的内容

### 空描述保存 [边界]
步骤:
1. 打开卡片详情，进入 Description 编辑模式
2. 清空所有内容
3. 点击保存

预期:
1. 进入编辑模式
2. 内容为空
3. 描述被清空保存，Description 区显示为空状态

### 超长描述 [边界]
步骤:
1. 进入 Description 编辑模式
2. 输入超过最大长度限制的内容
3. 点击保存

预期:
1. 进入编辑模式
2. 内容被输入
3. 系统提示内容超出长度限制，保存失败或内容被截断

### 未保存直接关闭卡片详情 [负向]
步骤:
1. 进入 Description 编辑模式
2. 输入部分内容
3. 不保存，直接点击卡片详情右上角的 X 关闭

预期:
1. 进入编辑模式
2. 内容被输入
3. 卡片详情关闭，已输入的内容丢失，下次打开时描述保持原状

### 编辑卡片描述 [正向]
步骤:
1. 在卡片详情 Description 区点击 Edit Description

预期:
1. 编辑卡片描述 成功完成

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
- `docs/For_Users/card.md#Card options`: "Description: Write the description for your card (to save click `Save` button or press `Ctrl` + `Enter`)."
- `docs/For_Users/card.md#Card options`: 功能点来源

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 编辑卡片描述_正向 | for_users | 用户已登录并进入看板视图，卡片详情已打开。 用户已登录，已进入看板并存在卡片 | 1. 打开卡片详情视图<br>2. 在 Description 区点击 "Edit Description" 或直接点击描述文本<br>3. 在 Markdown 编辑器中输入描述内容<br>4. 点击 "Save" 按钮保存<br>1. 打开卡片详情，进入 Description 编辑模式<br>2. 输入描述内容<br>3. 按 Ctrl + Enter 组合键<br>1. 在卡片详情 Description 区点击 Edit Description<br>1. 进入编辑状态<br>2. 修改内容<br>3. 点击取消 | 1. 卡片详情打开<br>2. 编辑器进入编辑模式<br>3. 内容被输入<br>4. 描述被保存，显示更新后的内容<br>1. 进入编辑模式<br>2. 内容被输入<br>3. 描述被保存，显示更新后的内容<br>1. 编辑卡片描述 成功完成<br>1. 编辑状态退出<br>2. 内容保持原样 | `docs/For_Users/card.md#Card options`: "Description: Write the description for your card (to save click `Save` button or press `Ctrl` + `Enter`)."<br>`docs/For_Users/card.md#Card options`: 功能点来源 |
| 编辑卡片描述_反向 | for_users | 用户已登录并进入看板视图，卡片详情已打开。 用户已登录，已进入看板并存在卡片 | 1. 打开卡片详情，进入 Description 编辑模式<br>2. 清空所有内容<br>3. 点击保存<br>1. 进入 Description 编辑模式<br>2. 输入超过最大长度限制的内容<br>3. 点击保存<br>1. 进入 Description 编辑模式<br>2. 输入部分内容<br>3. 不保存，直接点击卡片详情右上角的 X 关闭<br>1. 清空所有内容<br>2. 点击保存<br>1. 输入超过限制长度的内容<br>2. 点击保存 | 1. 进入编辑模式<br>2. 内容为空<br>3. 描述被清空保存，Description 区显示为空状态<br>1. 进入编辑模式<br>2. 内容被输入<br>3. 系统提示内容超出长度限制，保存失败或内容被截断<br>1. 进入编辑模式<br>2. 内容被输入<br>3. 卡片详情关闭，已输入的内容丢失，下次打开时描述保持原状<br>1. 提示内容不能为空或自动恢复默认值<br>1. 内容被截断或提示超出限制 | `docs/For_Users/card.md#Card options`: "Description: Write the description for your card (to save click `Save` button or press `Ctrl` + `Enter`)."<br>`docs/For_Users/card.md#Card options`: 功能点来源 |
