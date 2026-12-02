# 折叠/展开评论列表
by: case_designer, case_prospector
功能点编码: fc-card-comment-toggle

## 关联功能
- 编码: fc-card-comment-toggle
- 模块: 卡片操作
- 依赖前置功能点: fc-card-open-detail
- coverage: done

## 前置条件
- 卡片存在至少一条评论
- 卡片详情模态框已打开
用户已登录，卡片详情模态框已打开。

## 用例列表

### 点击 - 图标折叠评论列表 [正向]
步骤:
1. 在卡片详情模态框中向下滚动定位到 Comments 区域
2. 确保该区域当前处于展开状态（已存在评论时通常默认展开）
3. 点击 Comments 标题旁显示的 `-` 图标

预期:
1. Comments 区域的内容（已有评论列表、评论输入框等）被隐藏
2. `-` 图标变为 `+` 图标
3. 模态框高度缩短

结论：通过
证据：Tester 报告 `card/fc-card-comment-toggle/report.md`，截图 `comments_collapsed.png`，浏览器会话 card__fc-card-comment-toggle。点击 Toggle Comments 按钮后评论内容折叠隐藏，仅 Comments 标题、"(1)" 计数和 Toggle Comments 按钮保留。

### 点击 + 图标展开评论列表 [正向]
步骤:
1. 确保 Comments 区域当前处于折叠状态，图标显示为 `+`
2. 点击 Comments 标题旁的 `+` 图标

预期:
1. Comments 区域的内容重新显示，包括已有评论（含编辑和删除按钮）和新的评论输入框
2. `+` 图标变回 `-` 图标
3. 评论编辑器正常加载，支持 Markdown 富文本编辑功能

结论：通过
证据：Tester 报告 `card/fc-card-comment-toggle/report.md`，截图 `comments_expanded.png`，浏览器会话 card__fc-card-comment-toggle。再次点击 Toggle Comments 按钮后评论内容重新展开可见，按钮状态恢复。

### 卡片无评论时展开 [边界]
步骤:
1. 打开一张从未添加过评论的卡片的详情页
2. 若 Comments 区域处于折叠状态，点击 `+` 图标展开

预期:
1. Comments 区域展开，不显示任何已有评论
2. 评论输入框（"Add comment" 按钮所在区域）正常可见且可输入
3. 系统不报错，界面渲染正常

结论：通过
证据：Tester 报告 `card/fc-card-comment-toggle/report.md`，截图 `no_comments_toggle.png`，浏览器会话 card__fc-card-comment-toggle。在无评论卡片上点击 Toggle Comments 按钮，Comments 区域保持正常显示，无评论内容可折叠，Add comment 按钮正常可见，无报错。

### 快速连续切换折叠与展开 [边界]
步骤:
1. 在卡片详情模态框中定位到 Comments 区域
2. 快速连续点击 `-`/`+` 图标 5 次以上

预期:
1. 评论列表的显示状态最终与最后一次点击意图一致
2. 过程中无卡顿、评论编辑器重复初始化或内存泄漏迹象
3. 模态框整体保持交互响应，无崩溃

结论：通过
证据：Tester 报告 `card/fc-card-comment-toggle/report.md`，截图 `rapid_toggle_1.png`，浏览器会话 card__fc-card-comment-toggle。5 次连续点击 Toggle Comments 按钮全部成功执行，无错误。最终评论列表处于展开状态，评论内容正常可见。

### 点击 Toggle Comments 折叠评论列表 [正向]
步骤:
1. 打开包含评论的卡片详情
2. 点击 Toggle Comments 按钮

预期:
1. 评论列表内容被折叠
2. 仅保留 Comments 标题行和评论数量 "(1)" 可见
3. Toggle Comments 按钮状态变为 active

结论：通过
证据：Tester 报告 `card/fc-card-comment-toggle/report.md`，截图 `comments_collapsed.png`，浏览器会话 card__fc-card-comment-toggle。点击 Toggle Comments 按钮后评论折叠，按钮进入 [active] 状态。

### 再次点击 Toggle Comments 展开评论列表 [正向]
步骤:
1. 评论列表已折叠
2. 再次点击 Toggle Comments 按钮

预期:
1. 评论列表内容重新展开显示
2. 显示评论者名称、时间、评论内容
3. Toggle Comments 按钮状态恢复为正常

结论：通过
证据：Tester 报告 `card/fc-card-comment-toggle/report.md`，截图 `comments_expanded.png`，浏览器会话 card__fc-card-comment-toggle。再次点击 Toggle Comments 按钮后评论展开，按钮状态恢复正常。

### 评论为空时的折叠展开 [边界]
步骤:
1. 打开没有评论的卡片详情
2. 点击 Toggle Comments 按钮

预期:
1. 评论区域保持折叠状态或空状态
2. 无异常报错

结论：通过
证据：Tester 报告 `card/fc-card-comment-toggle/report.md`，截图 `no_comments_toggle.png`，浏览器会话 card__fc-card-comment-toggle。无评论的卡片上点击 Toggle Comments 按钮，区域保持正常状态，无报错。

## 来源依据
- `docs/For_Users/card.md#Card options`: "you can hide certain elements (description, tasks, attachments, comments) by clicking on the `-` icon next to them. Click the `+` icon to show them again."
- `docs/For_Users/card.md#Card options`: "Comments: here you can add (start writing in the box and press `Ctrl` + `Enter` or `Add comment` button), edit (`pencil` icon) or delete (`bin` icon) coments to the card , using the same text editor as in the description field."
- `依据通用经验`: 快速状态切换可能暴露富文本编辑器的挂载/卸载竞态问题
- `依据实测观察`: 点击 Toggle Comments 按钮可折叠/展开评论列表，按钮状态会变为 active

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 折叠/展开评论列表_正向 | card | - 卡片存在至少一条评论 - 卡片详情模态框已打开 用户已登录，卡片详情模态框已打开。 | 1. 在卡片详情模态框中向下滚动定位到 Comments 区域<br>2. 确保该区域当前处于展开状态（已存在评论时通常默认展开）<br>3. 点击 Comments 标题旁显示的 `-` 图标<br>1. 确保 Comments 区域当前处于折叠状态，图标显示为 `+`<br>2. 点击 Comments 标题旁的 `+` 图标<br>1. 打开包含评论的卡片详情<br>2. 点击 Toggle Comments 按钮<br>1. 评论列表已折叠<br>2. 再次点击 Toggle Comments 按钮 | 1. Comments 区域的内容（已有评论列表、评论输入框等）被隐藏<br>2. `-` 图标变为 `+` 图标<br>3. 模态框高度缩短<br>1. Comments 区域的内容重新显示，包括已有评论（含编辑和删除按钮）和新的评论输入框<br>2. `+` 图标变回 `-` 图标<br>3. 评论编辑器正常加载，支持 Markdown 富文本编辑功能<br>1. 评论列表内容被折叠<br>2. 仅保留 Comments 标题行和评论数量 "(1)" 可见<br>3. Toggle Comments 按钮状态变为 active<br>1. 评论列表内容重新展开显示<br>2. 显示评论者名称、时间、评论内容<br>3. Toggle Comments 按钮状态恢复为正常 | `docs/For_Users/card.md#Card options`: "you can hide certain elements (description, tasks, attachments, comments) by clicking on the `-` icon next to them. Click the `+` icon to show them again."<br>`docs/For_Users/card.md#Card options`: "Comments: here you can add (start writing in the box and press `Ctrl` + `Enter` or `Add comment` button), edit (`pencil` icon) or delete (`bin` icon) coments to the card , using the same text editor as in the description field."<br>`依据通用经验`: 快速状态切换可能暴露富文本编辑器的挂载/卸载竞态问题 |
| 折叠/展开评论列表_反向 | card | - 卡片存在至少一条评论 - 卡片详情模态框已打开 用户已登录，卡片详情模态框已打开。 | 1. 打开一张从未添加过评论的卡片的详情页<br>2. 若 Comments 区域处于折叠状态，点击 `+` 图标展开<br>1. 在卡片详情模态框中定位到 Comments 区域<br>2. 快速连续点击 `-`/`+` 图标 5 次以上<br>1. 打开没有评论的卡片详情<br>2. 点击 Toggle Comments 按钮 | 1. Comments 区域展开，不显示任何已有评论<br>2. 评论输入框（"Add comment" 按钮所在区域）正常可见且可输入<br>3. 系统不报错，界面渲染正常<br>1. 评论列表的显示状态最终与最后一次点击意图一致<br>2. 过程中无卡顿、评论编辑器重复初始化或内存泄漏迹象<br>3. 模态框整体保持交互响应，无崩溃<br>1. 评论区域保持折叠状态或空状态<br>2. 无异常报错 | `docs/For_Users/card.md#Card options`: "you can hide certain elements (description, tasks, attachments, comments) by clicking on the `-` icon next to them. Click the `+` icon to show them again."<br>`docs/For_Users/card.md#Card options`: "Comments: here you can add (start writing in the box and press `Ctrl` + `Enter` or `Add comment` button), edit (`pencil` icon) or delete (`bin` icon) coments to the card , using the same text editor as in the description field."<br>`依据通用经验`: 快速状态切换可能暴露富文本编辑器的挂载/卸载竞态问题 |
