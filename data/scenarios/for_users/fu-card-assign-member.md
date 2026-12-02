# 为卡片分配成员
by: case_designer, case_prospector
功能点编码: fu-card-assign-member

## 关联功能
- 编码: fu-card-assign-member
- 模块: For Users
- 依赖前置功能点: fc-board-view, fu-list-create, fc-card-open-detail

## 前置条件
用户已登录且已进入某看板视图；当前卡片详情已打开；看板已添加至少一个成员。
用户已登录，已进入看板，且看板中已添加至少一个成员

## 用例列表

### 为卡片分配成员 [正向]
步骤:
1. 在卡片详情视图右侧 Members 区域，点击 "+" 或 "Add Member" 按钮。
2. 在弹出的成员列表中，点击某一成员名称或复选框。
3. 观察卡片成员变化。

预期:
1. 弹出当前看板下所有已添加的成员列表，带有勾选标记（Tick symbol）。
2. 勾选后成员立即关联到当前卡片，卡片详情中该成员头像显示在 Members 区域。
3. 列表视图中的卡片上显示该成员头像缩略图。

### 取消分配成员 [替代]
步骤:
1. 在卡片详情 Members 区域，点击已分配成员旁的移除按钮（或再次点击取消勾选）。
2. 观察卡片成员变化。

预期:
1. 成员从当前卡片移除。
2. 卡片详情和列表视图中的成员显示同步消失。

### 分配非看板成员 [边界]
步骤:
1. 打开 Members 选择面板。
2. 查看可选成员列表。

预期:
1. 成员列表仅展示已添加到当前看板的成员。
2. 未加入看板的用户不可见或不可选。

### 为已有所有成员的卡片继续分配 [负向]
步骤:
1. 进入成员列表。
2. 查看未勾选的成员数量。

预期:
1. 若所有看板成员已分配，列表中所有成员均为勾选状态。
2. 无法重复分配同一成员。

### 为卡片分配已有成员 [正向]
步骤:
1. 在看板中悬停卡片，点击 "Edit Card" 打开上下文菜单
2. 选择 "Edit Members"
3. 在 Members 弹窗中点击目标成员（如 test_abc123）
4. 点击 Back 关闭弹窗

预期:
1. 卡片上显示该成员的头像缩写
2. 再次进入 Members 弹窗，该成员显示为已分配状态

### 在卡片详情中分配成员 [替代]
步骤:
1. 点击卡片标题打开卡片详情视图
2. 在右侧 Members 区域点击 "Add Member"
3. 选择目标成员

预期:
1. 成员成功分配到卡片
2. 卡片详情和看板视图均显示该成员头像

### 取消已分配的成员 [替代]
步骤:
1. 打开 Members 弹窗
2. 点击已分配的成员取消选中

预期:
1. 卡片上不再显示该成员头像

### 搜索不存在的成员 [边界]
步骤:
1. 打开 Members 弹窗
2. 在搜索框中输入不存在的人员名称（如 "nonexistent_user"）

预期:
1. 成员列表为空，无可选成员

### 尝试分配未加入看板的成员 [负向]
步骤:
1. 打开 Members 弹窗
2. 查看成员列表

预期:
1. 列表中仅显示已加入当前看板的成员，未加入者不可见

## 来源依据
- `docs/For_Users/card.md#Card options`: "Click on the plus icon to toggle assigning members to the card. Tick symbol indicates whether the member is assinged or not."
- `docs/For_Users/card.md#Card options`: "Note that only members that are added to the current board can be assigned to the card."
- `docs/For_Users/card.md#Card options`: "Members: Click on the plus icon to toggle assigning members to the card. Tick symbol indicates whether the member is assinged or not. Note that only members that are added to the current board can be assigned to the card."
- `依据实测观察`: Members 弹窗有搜索框和成员列表；点击成员可切换分配/取消分配；卡片上显示成员头像缩写

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 为卡片分配成员_正向 | for_users | 用户已登录且已进入某看板视图；当前卡片详情已打开；看板已添加至少一个成员。 用户已登录，已进入看板，且看板中已添加至少一个成员 | 1. 在卡片详情视图右侧 Members 区域，点击 "+" 或 "Add Member" 按钮。<br>2. 在弹出的成员列表中，点击某一成员名称或复选框。<br>3. 观察卡片成员变化。<br>1. 在卡片详情 Members 区域，点击已分配成员旁的移除按钮（或再次点击取消勾选）。<br>2. 观察卡片成员变化。<br>1. 在看板中悬停卡片，点击 "Edit Card" 打开上下文菜单<br>2. 选择 "Edit Members"<br>3. 在 Members 弹窗中点击目标成员（如 test_abc123）<br>4. 点击 Back 关闭弹窗<br>1. 点击卡片标题打开卡片详情视图<br>2. 在右侧 Members 区域点击 "Add Member"<br>3. 选择目标成员<br>1. 打开 Members 弹窗<br>2. 点击已分配的成员取消选中 | 1. 弹出当前看板下所有已添加的成员列表，带有勾选标记（Tick symbol）。<br>2. 勾选后成员立即关联到当前卡片，卡片详情中该成员头像显示在 Members 区域。<br>3. 列表视图中的卡片上显示该成员头像缩略图。<br>1. 成员从当前卡片移除。<br>2. 卡片详情和列表视图中的成员显示同步消失。<br>1. 卡片上显示该成员的头像缩写<br>2. 再次进入 Members 弹窗，该成员显示为已分配状态<br>1. 成员成功分配到卡片<br>2. 卡片详情和看板视图均显示该成员头像<br>1. 卡片上不再显示该成员头像 | `docs/For_Users/card.md#Card options`: "Click on the plus icon to toggle assigning members to the card. Tick symbol indicates whether the member is assinged or not."<br>`docs/For_Users/card.md#Card options`: "Note that only members that are added to the current board can be assigned to the card."<br>`docs/For_Users/card.md#Card options`: "Members: Click on the plus icon to toggle assigning members to the card. Tick symbol indicates whether the member is assinged or not. Note that only members that are added to the current board can be assigned to the card." |
| 为卡片分配成员_反向 | for_users | 用户已登录且已进入某看板视图；当前卡片详情已打开；看板已添加至少一个成员。 用户已登录，已进入看板，且看板中已添加至少一个成员 | 1. 打开 Members 选择面板。<br>2. 查看可选成员列表。<br>1. 进入成员列表。<br>2. 查看未勾选的成员数量。<br>1. 打开 Members 弹窗<br>2. 在搜索框中输入不存在的人员名称（如 "nonexistent_user"）<br>1. 打开 Members 弹窗<br>2. 查看成员列表 | 1. 成员列表仅展示已添加到当前看板的成员。<br>2. 未加入看板的用户不可见或不可选。<br>1. 若所有看板成员已分配，列表中所有成员均为勾选状态。<br>2. 无法重复分配同一成员。<br>1. 成员列表为空，无可选成员<br>1. 列表中仅显示已加入当前看板的成员，未加入者不可见 | `docs/For_Users/card.md#Card options`: "Click on the plus icon to toggle assigning members to the card. Tick symbol indicates whether the member is assinged or not."<br>`docs/For_Users/card.md#Card options`: "Note that only members that are added to the current board can be assigned to the card."<br>`docs/For_Users/card.md#Card options`: "Members: Click on the plus icon to toggle assigning members to the card. Tick symbol indicates whether the member is assinged or not. Note that only members that are added to the current board can be assigned to the card." |
