# 折叠/展开卡片描述
by: case_designer, case_prospector
功能点编码: fc-card-description-toggle

## 关联功能
- 编码: fc-card-description-toggle
- 模块: 卡片操作
- 依赖前置功能点: fc-card-open-detail

## 前置条件
- 卡片存在描述内容
- 卡片详情模态框已打开
用户已登录，卡片详情模态框已打开。

## 用例列表

### 点击 - 图标折叠描述 [正向]
步骤:
1. 在卡片详情模态框中定位到 Description 区域
2. 点击 Description 标题旁显示的 `-` 图标

预期:
1. Description 区域的内容被隐藏，仅保留区域标题行可见
2. `-` 图标变为 `+` 图标
3. 模态框整体高度缩短，其它区域保持不变

### 点击 + 图标展开描述 [正向]
步骤:
1. 确保 Description 区域当前处于折叠（隐藏）状态，图标显示为 `+`
2. 点击 Description 标题旁的 `+` 图标

预期:
1. Description 区域的内容重新显示，包括已保存的描述文本和编辑器入口
2. `+` 图标变回 `-` 图标
3. 模态框高度恢复以容纳描述内容

### 卡片无描述内容时展开 [边界]
步骤:
1. 打开一张从未添加过描述的卡片的详情页
2. 若 Description 区域处于折叠状态，点击 `+` 图标展开

预期:
1. Description 区域展开，显示为空白或占位提示（如 "Write a description..."）
2. 文本编辑器控件（编辑框、保存按钮等）正常可见且可用
3. 无报错或异常渲染

### 快速连续切换折叠与展开 [边界]
步骤:
1. 在卡片详情模态框中定位到 Description 区域
2. 快速连续点击 `-`/`+` 图标 5 次以上

预期:
1. Description 区域的显示状态最终与最后一次点击意图一致
2. 过程中无卡顿、闪烁或布局抖动
3. 无 JavaScript 报错导致整个模态框失效

### 点击 Toggle Description 折叠描述 [正向]
步骤:
1. 打开包含描述的卡片详情
2. 点击 Toggle Description 按钮

预期:
1. 描述区域内容被折叠
2. 仅保留 Description 标题行可见
3. Toggle Description 按钮状态变为 active

### 再次点击 Toggle Description 展开描述 [正向]
步骤:
1. 描述区域已折叠
2. 再次点击 Toggle Description 按钮

预期:
1. 描述区域内容重新展开显示
2. Toggle Description 按钮状态恢复为正常

### 描述为空时的折叠展开 [边界]
步骤:
1. 打开描述为空的卡片详情
2. 点击 Toggle Description 按钮

预期:
1. 描述区域保持折叠状态或空状态
2. 无异常报错

## 来源依据
- `docs/For_Users/card.md#Card options`: "you can hide certain elements (description, tasks, attachments, comments) by clicking on the `-` icon next to them. Click the `+` icon to show them again."
- `docs/For_Users/card.md#Card options`: "Description: Write the description for your card (to save click `Save` button or press `Ctrl` + `Enter`)"
- `依据通用经验`: 快速连续切换可能触发竞态条件或动画队列堆积
- `依据实测观察`: 点击 Toggle Description 按钮可折叠/展开卡片描述区域，按钮状态会变为 active

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 折叠/展开卡片描述_正向 | card | - 卡片存在描述内容 - 卡片详情模态框已打开 用户已登录，卡片详情模态框已打开。 | 1. 在卡片详情模态框中定位到 Description 区域<br>2. 点击 Description 标题旁显示的 `-` 图标<br>1. 确保 Description 区域当前处于折叠（隐藏）状态，图标显示为 `+`<br>2. 点击 Description 标题旁的 `+` 图标<br>1. 打开包含描述的卡片详情<br>2. 点击 Toggle Description 按钮<br>1. 描述区域已折叠<br>2. 再次点击 Toggle Description 按钮 | 1. Description 区域的内容被隐藏，仅保留区域标题行可见<br>2. `-` 图标变为 `+` 图标<br>3. 模态框整体高度缩短，其它区域保持不变<br>1. Description 区域的内容重新显示，包括已保存的描述文本和编辑器入口<br>2. `+` 图标变回 `-` 图标<br>3. 模态框高度恢复以容纳描述内容<br>1. 描述区域内容被折叠<br>2. 仅保留 Description 标题行可见<br>3. Toggle Description 按钮状态变为 active<br>1. 描述区域内容重新展开显示<br>2. Toggle Description 按钮状态恢复为正常 | `docs/For_Users/card.md#Card options`: "you can hide certain elements (description, tasks, attachments, comments) by clicking on the `-` icon next to them. Click the `+` icon to show them again."<br>`docs/For_Users/card.md#Card options`: "Description: Write the description for your card (to save click `Save` button or press `Ctrl` + `Enter`)"<br>`依据通用经验`: 快速连续切换可能触发竞态条件或动画队列堆积 |
| 折叠/展开卡片描述_反向 | card | - 卡片存在描述内容 - 卡片详情模态框已打开 用户已登录，卡片详情模态框已打开。 | 1. 打开一张从未添加过描述的卡片的详情页<br>2. 若 Description 区域处于折叠状态，点击 `+` 图标展开<br>1. 在卡片详情模态框中定位到 Description 区域<br>2. 快速连续点击 `-`/`+` 图标 5 次以上<br>1. 打开描述为空的卡片详情<br>2. 点击 Toggle Description 按钮 | 1. Description 区域展开，显示为空白或占位提示（如 "Write a description..."）<br>2. 文本编辑器控件（编辑框、保存按钮等）正常可见且可用<br>3. 无报错或异常渲染<br>1. Description 区域的显示状态最终与最后一次点击意图一致<br>2. 过程中无卡顿、闪烁或布局抖动<br>3. 无 JavaScript 报错导致整个模态框失效<br>1. 描述区域保持折叠状态或空状态<br>2. 无异常报错 | `docs/For_Users/card.md#Card options`: "you can hide certain elements (description, tasks, attachments, comments) by clicking on the `-` icon next to them. Click the `+` icon to show them again."<br>`docs/For_Users/card.md#Card options`: "Description: Write the description for your card (to save click `Save` button or press `Ctrl` + `Enter`)"<br>`依据通用经验`: 快速连续切换可能触发竞态条件或动画队列堆积 |
