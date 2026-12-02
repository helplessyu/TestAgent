# 打开卡片详情页 - 测试报告

功能点编码: fc-card-open-detail
功能点名称: 打开卡片详情页
执行日期: 2026-09-20
执行会话: card_open_detail
浏览器会话: card_open_detail (preset=basic)

## 测试结果汇总

| 用例 | 类型 | 结果 | 备注 |
|---|---|---|---|
| 点击卡片标题打开详情页 | 正向 | PASS | 模态框正常弹出，内容完整 |
| 创建卡片时 Ctrl+Enter 打开详情 | 替代 | PASS | 卡片创建后详情模态框自动弹出 |
| 从卡片菜单中选择打开 | 替代 | FAIL | Edit Card 按钮打开管理菜单，非详情模态框 |
| 连续快速多次点击同一卡片标题 | 边界 | PASS | 仅弹出单个模态框，无重叠 |
| 无权限用户尝试打开详情 | 负向 | BLOCKED | 需创建独立无权限用户账号 |
| 从看板视图点击卡片标题打开详情 | 正向 | PASS | 同正向场景 |
| 点击 "Edit Card" 按钮打开详情 | 替代 | FAIL | 弹出管理菜单而非详情模态框 |
| 直接访问 /cards/:id URL 打开详情 | 替代 | PASS | 详情模态框正常弹出 |
| 打开不存在卡片 ID 的详情页 | 负向 | PASS | 显示 "Card Not Found" |

## 详细结果

### 1. 点击卡片标题打开详情页 [正向] PASS

**操作**: 点击 "Different language of Getting Started?" 卡片标题（e189）
**结果**: 卡片详情模态框在屏幕右侧弹出，URL 变为 `/cards/1868167271470335978`
**验证**: 模态框内显示完整信息：
- 标题: Different language of Getting Started?
- 列表归属: Getting Started
- Subscribe/Mark as Done 按钮
- Edit Card/Close Card 按钮
- Members 区域
- Labels 区域
- Due Date 区域（显示 "17.10.2024 18:00"）
- Timer 区域
- Created 区域（显示 "uc-testabc123" / "20.09.2026 16:54"）
- Description 区域（含多语言说明文本）
- Tasks 区域
- Attachments 区域
- Comments 区域

**关闭**: 点击 Close Card 按钮（e925）关闭模态框

### 2. 创建卡片时 Ctrl+Enter 打开详情 [替代] PASS

**操作**: 在 Done 列表点击 Add Card → 输入 "Test Card CtrlEnter" → 按下 Ctrl+Enter
**结果**: 卡片 "Test Card CtrlEnter" 在 Done 列表中被创建，Done 列表卡片数从 0 变为 1，卡片详情模态框在屏幕右侧自动弹出，URL 变为 `/cards/1868173828778100494`
**验证**: 模态框显示刚创建的卡片，包含完整信息区域

### 3. 从卡片菜单中选择打开 [替代] FAIL

**操作**: 将鼠标悬停在卡片上，点击卡片上的 "Edit Card" 按钮（e296）
**结果**: 弹出卡片管理菜单（dialog），包含 Mark as Done / Edit Name / Edit Members / Edit Labels / Edit Due Date / Edit Timer / Move Card / Duplicate Card / Copy Link / Check Activity / Delete Card 选项
**问题**: 与场景文档预期不符。文档预期点击 Edit Card 应打开卡片详情模态框，但实际弹出的是管理菜单，而非详情模态框。详情模态框侧边栏未出现。
**缺陷**: `bugs/bug-fc-card-edit-not-open-detail.md`

### 4. 连续快速多次点击同一卡片标题 [边界] PASS

**操作**: 以极短间隔连续快速点击卡片标题 3 次
**结果**: 仅弹出单个卡片详情模态框，URL 变为最后一个点击的卡片 ID，无重叠模态框
**验证**: 页面中只出现一张卡片详情模态框

### 5. 无权限用户尝试打开详情 [负向] BLOCKED

**阻塞原因**: 无法在当前会话中创建无权限用户账号并测试。需要独立注册新用户、再将其从项目中移除——此操作需要后台管理权限，测试账号 uc-testabc123 为项目管理员，无法自行剥夺自身权限。

**建议**: 后续由具备管理员权限的测试人员完成此场景。

### 6. 从看板视图点击卡片标题打开详情 [正向] PASS

**操作**: 点击 "Different language of Getting Started?" 卡片标题
**结果**: 同场景 1，PASS。URL 变为 `/cards/:id` 格式，详情模态框正常弹出。

### 7. 点击 "Edit Card" 按钮打开详情 [替代] FAIL

**操作**: 点击卡片上的 "Edit Card" 按钮
**结果**: 同场景 3，弹出卡片管理菜单而非详情模态框
**缺陷**: `bugs/bug-fc-card-edit-not-open-detail.md`

### 8. 直接访问 /cards/:id URL 打开详情 [替代] PASS

**操作**: 在浏览器地址栏输入 `/cards/1868167271470335978` 并按 Enter
**结果**: 页面加载看板视图并自动打开对应卡片详情模态框，URL 保持 `/cards/<card_id>` 格式
**验证**: 模态框内容与直接点击打开一致，显示 "Different language of Getting Started?" 完整信息

### 9. 打开不存在卡片 ID 的详情页 [负向] PASS

**操作**: 在浏览器地址栏输入 `/cards/9999999999999999999`
**结果**: 页面显示 "Card Not Found" 标题，无空白模态框弹出
**验证**: 页面没有展示空白卡片详情模态框，系统正确处理了无效 ID

## 回归脚本

文件位置: `/scripts/card/fc-card-open-detail.sh`
浏览器会话: `card_open_detail`
脚本包含: 登录、正向场景、替代场景（Ctrl+Enter / 直接 URL）、边界场景、负向场景（无效 ID）

## 缺陷汇总

| 编号 | 缺陷文件 | 严重程度 | 描述 |
|---|---|---|---|
| 1 | bug-fc-card-edit-not-open-detail.md | medium | 点击 Edit Card 按钮弹出管理菜单而非详情模态框 |

## SOP 位置

实测流程: `/sop/card/fc-card-open-detail.md`
