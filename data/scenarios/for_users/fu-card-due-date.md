# 设置/编辑卡片到期日
by: case_designer, case_prospector
功能点编码: fu-card-due-date

## 关联功能
- 编码: fu-card-due-date
- 模块: For Users
- 依赖前置功能点: fc-board-view, fu-list-create, fc-card-open-detail

## 前置条件
用户已登录并进入看板视图，卡片详情已打开。
用户已登录，已进入看板并存在卡片

## 用例列表

### 添加到期日 [正向]
步骤:
1. 打开卡片详情视图
2. 在右侧 Due Date 区点击 "+" 图标
3. 在日期选择器中选择未来日期
4. 确认保存

预期:
1. 卡片详情打开
2. 日期选择器弹出
3. 日期被选中
4. 到期日显示在 Due Date 区，卡片列表视图也显示到期日标记

### 编辑已有到期日 [替代]
步骤:
1. 打开已设置到期日的卡片详情
2. 在 Due Date 区点击 pencil（编辑）图标
3. 选择新的日期
4. 确认保存

预期:
1. 卡片详情打开
2. 日期选择器弹出
3. 新日期被选中
4. 到期日更新为新日期

### 设置过去日期 [边界]
步骤:
1. 打开卡片详情，进入 Due Date 选择器
2. 选择过去的日期
3. 确认保存

预期:
1. 日期选择器弹出
2. 过去日期被选中
3. 系统保存该日期，到期日标记为红色（逾期状态）

### 设置远期日期超过两周 [边界]
步骤:
1. 打开卡片详情，进入 Due Date 选择器
2. 选择超过两周后的日期
3. 确认保存

预期:
1. 日期选择器弹出
2. 远期日期被选中
3. 到期日标记为灰色

### 设置两周内日期 [边界]
步骤:
1. 打开卡片详情，进入 Due Date 选择器
2. 选择从今天起两周内的日期
3. 确认保存

预期:
1. 日期选择器弹出
2. 日期被选中
3. 到期日标记为黄色

### 清除到期日 [边界]
步骤:
1. 打开已设置到期日的卡片详情
2. 进入 Due Date 编辑模式
3. 点击清除或删除当前日期
4. 确认保存

预期:
1. 卡片详情打开
2. 编辑模式打开
3. 日期被清除
4. Due Date 区恢复为 "Add Due Date" 状态

### 无效日期格式 [负向]
步骤:
1. 尝试在日期输入框中手动输入非法日期格式，例如 "2024-13-45"
2. 确认保存

预期:
1. 内容被输入
2. 系统提示日期格式无效，保存失败

### 设置/编辑卡片到期日 [正向]
步骤:
1. 在卡片详情右侧 Due Date 点击 Add Due Date

预期:
1. 设置/编辑卡片到期日 成功完成

### 通过其他入口操作 [替代]
步骤:
1. 通过菜单/快捷键等其他方式执行相同操作

预期:
1. 操作成功完成

### 无效输入 [负向]
步骤:
1. 输入无效数据
2. 提交

预期:
1. 提示输入无效

### 网络中断时操作 [边界]
步骤:
1. 断开网络
2. 执行操作

预期:
1. 提示网络异常
2. 操作未生效

### 未登录访问 [负向]
步骤:
1. 未登录状态下直接访问功能入口

预期:
1. 重定向到登录页

## 来源依据
- `docs/For_Users/card.md#Card options`: "Due date: Here you can add (click on `+` icon)/edit (`pencil` icon) the due date for the card. If the due date is furhter than two weeks, it will appear grey; if it is in the range of two weeks - yellow; if overdue - red."
- `docs/For_Users/card.md#Card options`: 功能点来源

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 设置/编辑卡片到期日_正向 | for_users | 用户已登录并进入看板视图，卡片详情已打开。 用户已登录，已进入看板并存在卡片 | 1. 打开卡片详情视图<br>2. 在右侧 Due Date 区点击 "+" 图标<br>3. 在日期选择器中选择未来日期<br>4. 确认保存<br>1. 打开已设置到期日的卡片详情<br>2. 在 Due Date 区点击 pencil（编辑）图标<br>3. 选择新的日期<br>4. 确认保存<br>1. 在卡片详情右侧 Due Date 点击 Add Due Date<br>1. 通过菜单/快捷键等其他方式执行相同操作 | 1. 卡片详情打开<br>2. 日期选择器弹出<br>3. 日期被选中<br>4. 到期日显示在 Due Date 区，卡片列表视图也显示到期日标记<br>1. 卡片详情打开<br>2. 日期选择器弹出<br>3. 新日期被选中<br>4. 到期日更新为新日期<br>1. 设置/编辑卡片到期日 成功完成<br>1. 操作成功完成 | `docs/For_Users/card.md#Card options`: "Due date: Here you can add (click on `+` icon)/edit (`pencil` icon) the due date for the card. If the due date is furhter than two weeks, it will appear grey; if it is in the range of two weeks - yellow; if overdue - red."<br>`docs/For_Users/card.md#Card options`: 功能点来源 |
| 设置/编辑卡片到期日_反向 | for_users | 用户已登录并进入看板视图，卡片详情已打开。 用户已登录，已进入看板并存在卡片 | 1. 打开卡片详情，进入 Due Date 选择器<br>2. 选择过去的日期<br>3. 确认保存<br>1. 打开卡片详情，进入 Due Date 选择器<br>2. 选择超过两周后的日期<br>3. 确认保存<br>1. 打开卡片详情，进入 Due Date 选择器<br>2. 选择从今天起两周内的日期<br>3. 确认保存<br>1. 打开已设置到期日的卡片详情<br>2. 进入 Due Date 编辑模式<br>3. 点击清除或删除当前日期<br>4. 确认保存<br>1. 尝试在日期输入框中手动输入非法日期格式，例如 "2024-13-45"<br>2. 确认保存<br>1. 输入无效数据<br>2. 提交<br>1. 断开网络<br>2. 执行操作<br>1. 未登录状态下直接访问功能入口 | 1. 日期选择器弹出<br>2. 过去日期被选中<br>3. 系统保存该日期，到期日标记为红色（逾期状态）<br>1. 日期选择器弹出<br>2. 远期日期被选中<br>3. 到期日标记为灰色<br>1. 日期选择器弹出<br>2. 日期被选中<br>3. 到期日标记为黄色<br>1. 卡片详情打开<br>2. 编辑模式打开<br>3. 日期被清除<br>4. Due Date 区恢复为 "Add Due Date" 状态<br>1. 内容被输入<br>2. 系统提示日期格式无效，保存失败<br>1. 提示输入无效<br>1. 提示网络异常<br>2. 操作未生效<br>1. 重定向到登录页 | `docs/For_Users/card.md#Card options`: "Due date: Here you can add (click on `+` icon)/edit (`pencil` icon) the due date for the card. If the due date is furhter than two weeks, it will appear grey; if it is in the range of two weeks - yellow; if overdue - red."<br>`docs/For_Users/card.md#Card options`: 功能点来源 |
