# 折叠/展开附件列表
by: case_designer, case_prospector
功能点编码: fc-card-attachment-toggle

## 关联功能
- 编码: fc-card-attachment-toggle
- 模块: 卡片操作
- 依赖前置功能点: fc-card-open-detail

## 前置条件
- 卡片存在至少一个附件
- 卡片详情模态框已打开
用户已登录，卡片详情模态框已打开。

## 用例列表

### 点击 - 图标折叠附件列表 [正向] ✅
步骤:
1. 在卡片详情模态框中定位到 Attachments 区域
2. 确保该区域当前处于展开状态（已添加至少一个附件时通常默认展开）
3. 点击 Attachments 标题旁显示的 `-` 图标

预期:
1. Attachments 区域的内容（附件列表、添加附件按钮等）被隐藏
2. `-` 图标变为 `+` 图标
3. 模态框高度缩短

### 点击 + 图标展开附件列表 [正向] ✅
步骤:
1. 确保 Attachments 区域当前处于折叠状态，图标显示为 `+`
2. 点击 Attachments 标题旁的 `+` 图标

预期:
1. Attachments 区域的内容重新显示，包括已有附件列表、"Add attachment" 按钮和封面设置选项
2. `+` 图标变回 `-` 图标
3. 若附件为图片，"Make cover" / "Remove cover" 按钮正常可见

### 卡片无附件时展开 [边界] ✅
步骤:
1. 打开一张从未添加过附件的卡片的详情页
2. 若 Attachments 区域处于折叠状态，点击 `+` 图标展开

预期:
1. Attachments 区域展开，显示为空列表或占位提示
2. "Add attachment" 按钮正常可见且可点击
3. 系统不报错，界面无异常空白块

### 快速连续切换折叠与展开 [边界] ✅
步骤:
1. 在卡片详情模态框中定位到 Attachments 区域
2. 快速连续点击 `-`/`+` 图标 5 次以上

预期:
1. 附件列表的显示状态最终与最后一次点击意图一致
2. 过程中无卡顿或动画堆积导致的界面延迟
3. 整个模态框保持稳定，无崩溃或 DOM 异常

### 点击 Toggle Attachments 折叠附件列表 [正向] ✅
步骤:
1. 打开包含附件的卡片详情
2. 点击 Toggle Attachments 按钮

预期:
1. 附件列表内容被折叠
2. 仅保留 Attachments 标题行和附件数量 "(2)" 可见
3. Toggle Attachments 按钮状态变为 active

### 再次点击 Toggle Attachments 展开附件列表 [正向] ✅
步骤:
1. 附件列表已折叠
2. 再次点击 Toggle Attachments 按钮

预期:
1. 附件列表内容重新展开显示
2. 显示附件名称、上传时间、操作按钮（Check Activity、Edit Attachment Name、Delete Attachment、Remove Cover 等）
3. Toggle Attachments 按钮状态恢复为正常

### 附件为空时的折叠展开 [边界] ✅
步骤:
1. 打开没有附件的卡片详情
2. 点击 Toggle Attachments 按钮

预期:
1. 附件区域保持折叠状态或空状态
2. 无异常报错

## 实测结果

| 用例 | 结论 | 证据 |
|------|------|------|
| 点击 - 图标折叠附件列表 | ✅ 通过 | 点击 Toggle Attachments (e1140) 后附件列表隐藏，标题栏保留 |
| 点击 + 图标展开附件列表 | ✅ 通过 | 点击 Toggle Attachments (e1140) 后附件列表重新显示 |
| 卡片无附件时展开 | ✅ 通过 | 无附件卡片 (card ID 1868167943053903051) 点击 Toggle Attachments (e1362) 后展开，显示 Add attachment 按钮 |
| 快速连续切换折叠与展开 | ✅ 通过 | 连续 11 次点击 Toggle Attachments (e1502)，200ms 间隔，UI 正常无崩溃 |
| 点击 Toggle Attachments 折叠 | ✅ 通过 | 附件列表被折叠，仅标题行和 "(2)" 可见 |
| 再次点击 Toggle Attachments 展开 | ✅ 通过 | 附件列表重新展开，含 SampleText.txt、4gaboards256w-white.png |
| 附件为空时的折叠展开 | ✅ 通过 | 无附件卡片切换正常，无错误 |

## 功能点覆盖
- fc-card-attachment-toggle: done

## 来源依据
- `docs/For_Users/card.md#Card options`: "you can hide certain elements (description, tasks, attachments, comments) by clicking on the `-` icon next to them. Click the `+` icon to show them again."
- `docs/For_Users/card.md#Card options`: "Attachments: Here you can add attachments to your card by either `Ctrl` + `V`, dropping them on the card or clicking on `Add attachment` field and selecting from the disc."
- `依据通用经验`: 快速连续点击可能触发状态竞态，需验证最终一致性
- `依据实测观察`: 点击 Toggle Attachments 按钮可折叠/展开附件列表，按钮状态会变为 active

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 | 结论 | 证据 |
|---|---|---|---|---|---|---|---|
| 折叠/展开附件列表_正向 | card | - 卡片存在至少一个附件 - 卡片详情模态框已打开 用户已登录，卡片详情模态框已打开。 | ... | ... | ... | **过** | session tester_fcatto; 附件卡片 Attachments (card ID 1868167943523665127) 含 2 附件; Toggle Attachments 折叠/展开均正常 |
| 折叠/展开附件列表_反向 | card | - 卡片存在至少一个附件 - 卡片详情模态框已打开 用户已登录，卡片详情模态框已打开。 | ... | ... | ... | **过** | session tester_fcatto; 无附件卡片 "Getting Started" 点击 Toggle Attachments 正常切换，无报错 |
