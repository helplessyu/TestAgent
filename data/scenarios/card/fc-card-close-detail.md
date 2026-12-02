# 关闭卡片详情页
by: case_designer, case_prospector
功能点编码: fc-card-close-detail

## 关联功能
- 编码: fc-card-close-detail
- 模块: 卡片操作
- 依赖前置功能点: fc-card-open-detail

## 前置条件
- 卡片详情模态框已打开
用户已登录，当前看板中至少有一张卡片，且卡片详情模态框已处于打开状态。

## 用例列表

### 点击右上角 X 按钮关闭详情页 [正向]
步骤:
1. 确保卡片详情模态框已打开
2. 点击模态框右上角的 X 按钮

预期:
1. 卡片详情模态框平滑关闭并从屏幕右侧消失
2. 看板视图恢复为完整可见状态
3. 未保存的编辑内容视系统策略决定是否保留或提示

### 点击模态框外部区域关闭详情页 [替代]
步骤:
1. 确保卡片详情模态框已打开
2. 点击模态框左侧露出的看板背景区域

预期:
1. 卡片详情模态框关闭
2. 看板视图恢复正常交互

### 按 ESC 键关闭详情页 [替代]
步骤:
1. 确保卡片详情模态框已打开
2. 按下键盘 ESC 键

预期:
1. 卡片详情模态框关闭
2. 焦点回到看板视图

### 存在未保存内容时关闭详情页 [边界]
步骤:
1. 打开卡片详情模态框
2. 在描述文本编辑器中输入新内容，但不点击 Save 或按 Ctrl+Enter
3. 观察编辑器右下角出现黄色 "local changes" 提示
4. 点击右上角 X 按钮或按 ESC 键关闭模态框

预期:
1. 系统根据实现策略执行以下之一：弹出确认弹窗询问是否放弃未保存更改；或自动保存草稿；或静默关闭但保留编辑按钮以便恢复
2. 用户明确知晓未保存内容的状态

### 点击右上角 X 按钮关闭卡片详情 [正向]
步骤:
1. 打开卡片详情模态框
2. 点击右上角 Close Card 按钮（X 图标）

预期:
1. 卡片详情模态框关闭
2. URL 从 /cards/:id 恢复为 /boards/:id
3. 看板视图保持可见

### 点击 ESC 键关闭卡片详情 [替代]
步骤:
1. 打开卡片详情模态框
2. 按 ESC 键

预期:
1. 卡片详情模态框关闭
2. 页面恢复为看板视图

### 点击模态框外部区域关闭卡片详情 [替代]
步骤:
1. 打开卡片详情模态框
2. 点击模态框外部灰色区域

预期:
1. 卡片详情模态框关闭
2. 页面恢复为看板视图

### 关闭详情时未保存的编辑内容丢失 [边界]
步骤:
1. 打开卡片详情模态框
2. 编辑卡片标题但不保存
3. 点击 Close Card 按钮关闭模态框
4. 重新打开卡片详情

预期:
1. 模态框正常关闭
2. 重新打开后标题仍为原内容，未保存的编辑内容丢失

## 来源依据
- `docs/For_Users/card.md#Card options`: "the `X` button will close the card view."
- `docs/For_Users/card.md#Text editor`: "notice the yellow text local changes - it shows that the text is still in edit mode and the changes are not yet registered on the server"
- `依据通用经验`: ESC 键是关闭模态框的通用快捷方式
- `依据通用经验`: 点击模态框外部区域关闭是常见的交互模式
- `依据实测观察`: 点击右上角 Close Card 按钮可关闭卡片详情模态框，URL 恢复为 /boards/:id

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 关闭卡片详情页_正向 | card | - 卡片详情模态框已打开 用户已登录，当前看板中至少有一张卡片，且卡片详情模态框已处于打开状态。 | 1. 确保卡片详情模态框已打开<br>2. 点击模态框右上角的 X 按钮<br>1. 确保卡片详情模态框已打开<br>2. 点击模态框左侧露出的看板背景区域<br>1. 确保卡片详情模态框已打开<br>2. 按下键盘 ESC 键<br>1. 打开卡片详情模态框<br>2. 点击右上角 Close Card 按钮（X 图标）<br>1. 打开卡片详情模态框<br>2. 按 ESC 键<br>1. 打开卡片详情模态框<br>2. 点击模态框外部灰色区域 | 1. 卡片详情模态框平滑关闭并从屏幕右侧消失<br>2. 看板视图恢复为完整可见状态<br>3. 未保存的编辑内容视系统策略决定是否保留或提示<br>1. 卡片详情模态框关闭<br>2. 看板视图恢复正常交互<br>1. 卡片详情模态框关闭<br>2. 焦点回到看板视图<br>1. 卡片详情模态框关闭<br>2. URL 从 /cards/:id 恢复为 /boards/:id<br>3. 看板视图保持可见<br>1. 卡片详情模态框关闭<br>2. 页面恢复为看板视图<br>1. 卡片详情模态框关闭<br>2. 页面恢复为看板视图 | `docs/For_Users/card.md#Card options`: "the `X` button will close the card view."<br>`docs/For_Users/card.md#Text editor`: "notice the yellow text local changes - it shows that the text is still in edit mode and the changes are not yet registered on the server"<br>`依据通用经验`: ESC 键是关闭模态框的通用快捷方式<br>`依据通用经验`: 点击模态框外部区域关闭是常见的交互模式 |
| 关闭卡片详情页_反向 | card | - 卡片详情模态框已打开 用户已登录，当前看板中至少有一张卡片，且卡片详情模态框已处于打开状态。 | 1. 打开卡片详情模态框<br>2. 在描述文本编辑器中输入新内容，但不点击 Save 或按 Ctrl+Enter<br>3. 观察编辑器右下角出现黄色 "local changes" 提示<br>4. 点击右上角 X 按钮或按 ESC 键关闭模态框<br>1. 打开卡片详情模态框<br>2. 编辑卡片标题但不保存<br>3. 点击 Close Card 按钮关闭模态框<br>4. 重新打开卡片详情 | 1. 系统根据实现策略执行以下之一：弹出确认弹窗询问是否放弃未保存更改；或自动保存草稿；或静默关闭但保留编辑按钮以便恢复<br>2. 用户明确知晓未保存内容的状态<br>1. 模态框正常关闭<br>2. 重新打开后标题仍为原内容，未保存的编辑内容丢失 | `docs/For_Users/card.md#Card options`: "the `X` button will close the card view."<br>`docs/For_Users/card.md#Text editor`: "notice the yellow text local changes - it shows that the text is still in edit mode and the changes are not yet registered on the server"<br>`依据通用经验`: ESC 键是关闭模态框的通用快捷方式<br>`依据通用经验`: 点击模态框外部区域关闭是常见的交互模式 |
