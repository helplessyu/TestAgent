# 打开卡片详情页
by: case_designer, case_prospector
功能点编码: fc-card-open-detail

## 关联功能
- 编码: fc-card-open-detail
- 模块: 卡片操作
- 依赖前置功能点: fc-board-view, fu-list-create, fc-account-local-login

## 前置条件
- 用户已加入至少一个项目和一个看板
- 用户已登录
- 看板中至少存在一张卡片
用户已登录且当前位于看板视图页面；看板中至少存在一个已创建的列表和一张卡片。

## 用例列表

### 点击卡片标题打开详情页 [正向]
步骤:
1. 在看板视图中找到任意一张已存在的卡片
2. 点击该卡片的标题区域

预期:
1. 屏幕右侧弹出卡片详情模态框
2. 模态框内正确显示该卡片的标题、所在列表、成员、标签、描述、任务、附件、评论等信息
3. 背景看板页面保持可交互状态

### 创建卡片时立即打开详情页 [替代]
步骤:
1. 在看板列表底部点击 "+ Add Card" 按钮
2. 输入卡片标题
3. 按下键盘组合键 Ctrl + Enter

预期:
1. 卡片在看板列表中被成功创建
2. 卡片详情模态框在屏幕右侧自动弹出，显示刚创建的卡片

### 从卡片菜单中选择打开 [替代]
步骤:
1. 将鼠标悬停在某张卡片上
2. 点击卡片右上角出现的三点图标（ellipsis）
3. 在弹出的卡片菜单中选择打开卡片选项（如有此选项）或再次点击卡片标题

预期:
1. 卡片详情模态框在屏幕右侧弹出
2. 模态框内显示该卡片的完整信息

### 连续快速多次点击同一卡片标题 [边界]
步骤:
1. 在看板视图中定位一张卡片
2. 以极短间隔连续快速点击该卡片标题 3 次以上

预期:
1. 仅弹出单个卡片详情模态框，不会出现重叠的多个模态框
2. 模态框内容正常显示，无渲染异常

### 无权限用户尝试打开卡片详情 [负向]
步骤:
1. 以无查看权限的用户身份登录（或被移除出项目的成员）
2. 尝试点击看板中的卡片标题

预期:
1. 卡片详情模态框不弹出，或页面提示无权限访问该看板/卡片
2. 系统不泄露卡片敏感信息

### 从看板视图点击卡片标题打开详情 [正向]
步骤:
1. 进入看板视图
2. 点击任意卡片标题

预期:
1. 页面 URL 变为 /cards/:id
2. 右侧弹出卡片详情模态框
3. 模态框顶部显示卡片标题
4. 模态框内显示 Members、Labels、Due Date、Timer、Created、Description、Tasks、Attachments、Comments 等区域

### 从看板视图点击卡片上的 "Edit Card" 按钮打开详情 [替代]
步骤:
1. 进入看板视图
2. 点击卡片上的 "Edit Card" 按钮

预期:
1. 卡片详情模态框正常打开
2. 与点击卡片标题行为一致

### 直接访问 /cards/:id URL 打开详情 [替代]
步骤:
1. 在浏览器地址栏直接输入 /cards/:id
2. 按 Enter

预期:
1. 页面加载看板视图并自动打开对应卡片详情模态框
2. 模态框内容与直接点击打开一致

### 打开不存在卡片 ID 的详情页 [负向]
步骤:
1. 在浏览器地址栏输入无效的 /cards/9999999999999999999

预期:
1. 页面显示 404 或无法找到卡片提示
2. 不会展示空白模态框

## 来源依据
- `docs/For_Users/card.md#Card View overview`: "When you click on the card, the card view will show up at the right side of your screen."
- `docs/For_Users/card.md#Creating, moving and deleting cards`: "press `Ctrl` + `Enter` combination to create the card and immidiately open it."
- `依据通用经验`: 连续快速点击可能导致重复弹窗，需验证防重复机制
- `依据通用经验`: 无权限用户不应能访问受限资源
- `依据实测观察`: 卡片详情页可从看板视图卡片标题或 Edit Card 按钮打开，也可通过直接访问 /cards/:id URL 打开

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 打开卡片详情页_正向 | card | - 用户已加入至少一个项目和一个看板 - 用户已登录 - 看板中至少存在一张卡片 用户已登录且当前位于看板视图页面；看板中至少存在一个已创建的列表和一张卡片。 | 1. 在看板视图中找到任意一张已存在的卡片<br>2. 点击该卡片的标题区域<br>1. 在看板列表底部点击 "+ Add Card" 按钮<br>2. 输入卡片标题<br>3. 按下键盘组合键 Ctrl + Enter<br>1. 将鼠标悬停在某张卡片上<br>2. 点击卡片右上角出现的三点图标（ellipsis）<br>3. 在弹出的卡片菜单中选择打开卡片选项（如有此选项）或再次点击卡片标题<br>1. 进入看板视图<br>2. 点击任意卡片标题<br>1. 进入看板视图<br>2. 点击卡片上的 "Edit Card" 按钮<br>1. 在浏览器地址栏直接输入 /cards/:id<br>2. 按 Enter | 1. 屏幕右侧弹出卡片详情模态框<br>2. 模态框内正确显示该卡片的标题、所在列表、成员、标签、描述、任务、附件、评论等信息<br>3. 背景看板页面保持可交互状态<br>1. 卡片在看板列表中被成功创建<br>2. 卡片详情模态框在屏幕右侧自动弹出，显示刚创建的卡片<br>1. 卡片详情模态框在屏幕右侧弹出<br>2. 模态框内显示该卡片的完整信息<br>1. 页面 URL 变为 /cards/:id<br>2. 右侧弹出卡片详情模态框<br>3. 模态框顶部显示卡片标题<br>4. 模态框内显示 Members、Labels、Due Date、Timer、Created、Description、Tasks、Attachments、Comments 等区域<br>1. 卡片详情模态框正常打开<br>2. 与点击卡片标题行为一致<br>1. 页面加载看板视图并自动打开对应卡片详情模态框<br>2. 模态框内容与直接点击打开一致 | `docs/For_Users/card.md#Card View overview`: "When you click on the card, the card view will show up at the right side of your screen."<br>`docs/For_Users/card.md#Creating, moving and deleting cards`: "press `Ctrl` + `Enter` combination to create the card and immidiately open it."<br>`依据通用经验`: 连续快速点击可能导致重复弹窗，需验证防重复机制<br>`依据通用经验`: 无权限用户不应能访问受限资源 |
| 打开卡片详情页_反向 | card | - 用户已加入至少一个项目和一个看板 - 用户已登录 - 看板中至少存在一张卡片 用户已登录且当前位于看板视图页面；看板中至少存在一个已创建的列表和一张卡片。 | 1. 在看板视图中定位一张卡片<br>2. 以极短间隔连续快速点击该卡片标题 3 次以上<br>1. 以无查看权限的用户身份登录（或被移除出项目的成员）<br>2. 尝试点击看板中的卡片标题<br>1. 在浏览器地址栏输入无效的 /cards/9999999999999999999 | 1. 仅弹出单个卡片详情模态框，不会出现重叠的多个模态框<br>2. 模态框内容正常显示，无渲染异常<br>1. 卡片详情模态框不弹出，或页面提示无权限访问该看板/卡片<br>2. 系统不泄露卡片敏感信息<br>1. 页面显示 404 或无法找到卡片提示<br>2. 不会展示空白模态框 | `docs/For_Users/card.md#Card View overview`: "When you click on the card, the card view will show up at the right side of your screen."<br>`docs/For_Users/card.md#Creating, moving and deleting cards`: "press `Ctrl` + `Enter` combination to create the card and immidiately open it."<br>`依据通用经验`: 连续快速点击可能导致重复弹窗，需验证防重复机制<br>`依据通用经验`: 无权限用户不应能访问受限资源 |
