# 查看看板成员
by: case_prospector
功能点编码: fu-board-view-members

## 关联功能
- 编码: fu-board-view-members
- 模块: for_users
- 依赖前置功能点: fc-board-view

## 前置条件
用户已登录且当前位于看板页面

## 用例列表

### 通过菜单查看成员 [正向]
步骤:
1. 在看板页面点击菜单按钮
2. 选择 "Board Members" 或成员选项
3. 查看成员列表

预期:
1. 菜单展开并显示成员选项
2. 弹出成员列表对话框，显示所有看板成员（头像、用户名、邮箱等）

### 在侧边栏查看成员 [替代]
步骤:
1. 观察看板页面右侧或顶部的成员头像区
2. 悬停或点击头像查看详情

预期:
1. 成员头像以列表形式展示
2. 悬停显示成员详细信息

### 查看成员过滤 [边界]
步骤:
1. 在成员列表中点击某成员
2. 观察看板卡片过滤效果

预期:
1. 看板仅显示该成员负责的卡片
2. 或成员列表仅做展示，不触发过滤（依实现而定）

## 来源依据
- `docs/For_Users/board.md#Board additional options`: Board additional options - Board Members
- `依据实测观察`: 菜单中包含查看成员选项，可查看看板下所有成员

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 查看看板成员_正向 | unknown | 用户已登录且当前位于看板页面 | 1. 在看板页面点击菜单按钮<br>2. 选择 "Board Members" 或成员选项<br>3. 查看成员列表<br>1. 观察看板页面右侧或顶部的成员头像区<br>2. 悬停或点击头像查看详情 | 1. 菜单展开并显示成员选项<br>2. 弹出成员列表对话框，显示所有看板成员（头像、用户名、邮箱等）<br>1. 成员头像以列表形式展示<br>2. 悬停显示成员详细信息 | `docs/For_Users/board.md#Board additional options`: Board additional options - Board Members |
| 查看看板成员_反向 | unknown | 用户已登录且当前位于看板页面 | 1. 在成员列表中点击某成员<br>2. 观察看板卡片过滤效果 | 1. 看板仅显示该成员负责的卡片<br>2. 或成员列表仅做展示，不触发过滤（依实现而定） | `docs/For_Users/board.md#Board additional options`: Board additional options - Board Members |
