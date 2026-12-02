# 添加卡片清单
by: case_prospector
功能点编码: fu-card-checklist-add

## 关联功能
- 编码: fu-card-checklist-add
- 模块: for_users
- 依赖前置功能点: fc-card-view

## 前置条件
用户已登录且已进入卡片详情页

## 用例列表

### 添加新清单 [正向]
步骤:
1. 在卡片详情页找到 "Checklists" 区域
2. 点击 "Add Checklist" 或添加清单按钮
3. 输入清单标题
4. 添加清单项
5. 保存

预期:
1. 新清单出现在卡片详情页
2. 清单项可添加、可勾选
3. 进度条显示完成比例

### 添加多个清单 [替代]
步骤:
1. 在卡片中添加多个清单
2. 观察列表变化

预期:
1. 多个清单同时显示在卡片详情页
2. 每个清单独立管理

### 添加空清单 [边界]
步骤:
1. 点击添加清单
2. 不输入标题直接保存

预期:
1. 系统提示清单标题不能为空
2. 或允许空标题，显示默认名称

## 来源依据
- `docs/For_Users/board.md#Card Details`: Card Details - Checklists
- `依据实测观察`: 卡片详情页有 Checklists 区域，支持添加和管理清单

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 添加卡片清单_正向 | unknown | 用户已登录且已进入卡片详情页 | 1. 在卡片详情页找到 "Checklists" 区域<br>2. 点击 "Add Checklist" 或添加清单按钮<br>3. 输入清单标题<br>4. 添加清单项<br>5. 保存<br>1. 在卡片中添加多个清单<br>2. 观察列表变化 | 1. 新清单出现在卡片详情页<br>2. 清单项可添加、可勾选<br>3. 进度条显示完成比例<br>1. 多个清单同时显示在卡片详情页<br>2. 每个清单独立管理 | `docs/For_Users/board.md#Card Details`: Card Details - Checklists |
| 添加卡片清单_反向 | unknown | 用户已登录且已进入卡片详情页 | 1. 点击添加清单<br>2. 不输入标题直接保存 | 1. 系统提示清单标题不能为空<br>2. 或允许空标题，显示默认名称 | `docs/For_Users/board.md#Card Details`: Card Details - Checklists |
