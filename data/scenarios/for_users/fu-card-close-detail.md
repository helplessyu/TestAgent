# 关闭卡片详情视图
by: case_designer, case_prospector
功能点编码: fu-card-close-detail

## 关联功能
- 编码: fu-card-close-detail
- 模块: For Users
- 依赖前置功能点: fc-card-open-detail

## 前置条件
用户已登录且已进入某看板视图；当前已打开某张卡片的详情视图。
用户已登录，且已进入某张卡片的详情视图

## 用例列表

### 点击 X 按钮关闭卡片详情 [正向]
步骤:
1. 在卡片详情视图右上角，点击 "X" 关闭按钮。

预期:
1. 卡片详情视图从右侧滑出/消失。
2. 看板视图恢复为完整宽度，可正常操作列表和卡片。
3. 卡片详情的所有未保存更改（若有自动保存则无需此顾虑）不会丢失。

### 点击卡片详情外部区域关闭 [替代]
步骤:
1. 在卡片详情打开状态下，点击看板背景/遮罩层。

预期:
1. 卡片详情视图关闭。
2. 看板视图恢复完整操作状态。

### 关闭时存在未保存的描述更改 [边界]
步骤:
1. 在卡片详情中编辑 Description 文本。
2. 不点击 Save，直接点击 "X" 按钮关闭。

预期:
1. 若系统支持自动保存，更改已自动保存，关闭无异常。
2. 若不支持自动保存，系统弹出提示 "You have unsaved changes, do you want to save?" 或类似确认。
3. 关闭后重新打开该卡片，描述内容状态与系统行为一致。

### 点击 Close Card 按钮关闭详情 [正向]
步骤:
1. 在看板中点击卡片标题打开详情视图
2. 在详情视图右上角点击 "Close Card" 按钮（X 图标）

预期:
1. 卡片详情视图关闭
2. 页面返回到看板视图，卡片位置可见

### 按 ESC 键关闭详情 [替代]
步骤:
1. 打开卡片详情视图
2. 按下键盘 ESC 键

预期:
1. 卡片详情视图关闭，返回看板视图

### 点击详情外区域关闭 [替代]
步骤:
1. 打开卡片详情视图
2. 点击详情视图外的半透明遮罩区域

预期:
1. 卡片详情视图关闭，返回看板视图

## 来源依据
- `docs/For_Users/card.md#Card options`: "the `X` button will close the card view."
- `docs/For_Users/card.md#Card View overview`: "When you click on the card, the card view will show up at the right side of your screen."
- `docs/For_Users/card.md#Card options`: "Close Card: Close the details of the card and return to the board."
- `依据实测观察`: 卡片详情右上角有 Close Card 按钮（X 图标），点击后成功关闭详情

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 关闭卡片详情视图_正向 | for_users | 用户已登录且已进入某看板视图；当前已打开某张卡片的详情视图。 用户已登录，且已进入某张卡片的详情视图 | 1. 在卡片详情视图右上角，点击 "X" 关闭按钮。<br>1. 在卡片详情打开状态下，点击看板背景/遮罩层。<br>1. 在看板中点击卡片标题打开详情视图<br>2. 在详情视图右上角点击 "Close Card" 按钮（X 图标）<br>1. 打开卡片详情视图<br>2. 按下键盘 ESC 键<br>1. 打开卡片详情视图<br>2. 点击详情视图外的半透明遮罩区域 | 1. 卡片详情视图从右侧滑出/消失。<br>2. 看板视图恢复为完整宽度，可正常操作列表和卡片。<br>3. 卡片详情的所有未保存更改（若有自动保存则无需此顾虑）不会丢失。<br>1. 卡片详情视图关闭。<br>2. 看板视图恢复完整操作状态。<br>1. 卡片详情视图关闭<br>2. 页面返回到看板视图，卡片位置可见<br>1. 卡片详情视图关闭，返回看板视图<br>1. 卡片详情视图关闭，返回看板视图 | `docs/For_Users/card.md#Card options`: "the `X` button will close the card view."<br>`docs/For_Users/card.md#Card View overview`: "When you click on the card, the card view will show up at the right side of your screen."<br>`docs/For_Users/card.md#Card options`: "Close Card: Close the details of the card and return to the board." |
| 关闭卡片详情视图_反向 | for_users | 用户已登录且已进入某看板视图；当前已打开某张卡片的详情视图。 用户已登录，且已进入某张卡片的详情视图 | 1. 在卡片详情中编辑 Description 文本。<br>2. 不点击 Save，直接点击 "X" 按钮关闭。 | 1. 若系统支持自动保存，更改已自动保存，关闭无异常。<br>2. 若不支持自动保存，系统弹出提示 "You have unsaved changes, do you want to save?" 或类似确认。<br>3. 关闭后重新打开该卡片，描述内容状态与系统行为一致。 | `docs/For_Users/card.md#Card options`: "the `X` button will close the card view."<br>`docs/For_Users/card.md#Card View overview`: "When you click on the card, the card view will show up at the right side of your screen."<br>`docs/For_Users/card.md#Card options`: "Close Card: Close the details of the card and return to the board." |
