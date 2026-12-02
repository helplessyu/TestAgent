# 折叠/展开侧边栏
by: case_designer, case_prospector
功能点编码: fc-sidebar-hide-sidebar

## 关联功能
- 编码: fc-sidebar-hide-sidebar
- 模块: 侧边栏导航
- 依赖前置功能点: 无

## 前置条件
- 当前页面显示侧边栏
- 用户已登录
用户已登录系统，侧边栏处于可见（展开）状态

## 用例列表

### 点击左上角图标折叠侧边栏 [正向]
步骤:
1. 在当前页面（任意看板/项目视图）下，将鼠标移至左上角 4ga Boards Logo 左侧
2. 点击横条与箭头图标（Hide Sidebar 按钮）

预期:
1. 图标可见
2. 侧边栏向左收起，主内容区域宽度扩展填满；图标变为展开（Show Sidebar）状态

### 点击左上角图标展开侧边栏 [正向]
步骤:
1. 在侧边栏已折叠的状态下，将鼠标移至左上角
2. 点击展开（Show Sidebar）图标

预期:
1. 展开图标可见
2. 侧边栏从左侧重新滑出展开，主内容区域相应收窄；图标恢复为折叠（Hide Sidebar）状态

### 在个人设置中调整侧边栏宽度 [替代]
步骤:
1. 进入个人设置页面（Personal Settings）
2. 找到侧边栏宽度（sidebar width）相关选项
3. 调整宽度值或拖动宽度滑块
4. 保存设置

预期:
1. 设置页面正常加载
2. 侧边栏宽度选项可见
3. 宽度调整实时预览或保存后生效
4. 返回看板页面，侧边栏按新宽度显示

### 侧边栏已折叠时重复点击折叠按钮 [边界]
步骤:
1. 将侧边栏折叠
2. 再次连续多次点击折叠按钮（Hide Sidebar）

预期:
1. 侧边栏收起
2. 侧边栏保持收起状态，无异常抖动或报错

### 折叠侧边栏 [正向]
步骤:
1. 在 Dashboard 页面查看侧边栏
2. 确认侧边栏处于展开状态
3. 点击侧边栏顶部的 "Hide Sidebar" 按钮

预期:
1. 侧边栏正常显示，宽度约为 1/4 屏幕
2. 侧边栏展开
3. 侧边栏折叠隐藏，仅显示 "Show Sidebar" 按钮，主内容区宽度扩展至全屏

### 展开侧边栏 [正向]
步骤:
1. 确认侧边栏处于折叠状态
2. 点击 "Show Sidebar" 按钮

预期:
1. 侧边栏折叠，仅显示展开按钮
2. 侧边栏展开显示，按钮变为 "Hide Sidebar"

### 折叠状态下导航页面 [边界]
步骤:
1. 折叠侧边栏
2. 点击主内容区的项目或看板链接进行页面跳转

预期:
1. 侧边栏折叠
2. 页面跳转后，侧边栏仍保持折叠状态

### 折叠状态下刷新页面 [边界]
步骤:
1. 折叠侧边栏
2. 刷新浏览器页面

预期:
1. 侧边栏折叠
2. 页面重新加载后，侧边栏仍保持折叠状态

## 来源依据
- `docs/For_Users/sidebar.md#bar and arrow icon`: "You can show/hide the sidebar using the bar and arrow icon in the top-left corner, left of 4ga Boards logo."
- `docs/For_Users/sidebar.md#personal settings`: "You can change sidebar width inside personal settings."
- `依据通用经验`: 重复操作/状态保持为通用边界场景
- `依据实测观察`: 实测观察到点击 "Hide Sidebar" 后侧边栏完全折叠，按钮变为 "Show Sidebar"；再次点击后边栏展开
- `依据通用经验`: 状态持久化、跨页面保持

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 折叠/展开侧边栏_正向 | sidebar | - 当前页面显示侧边栏 - 用户已登录 用户已登录系统，侧边栏处于可见（展开）状态 | 1. 在当前页面（任意看板/项目视图）下，将鼠标移至左上角 4ga Boards Logo 左侧<br>2. 点击横条与箭头图标（Hide Sidebar 按钮）<br>1. 在侧边栏已折叠的状态下，将鼠标移至左上角<br>2. 点击展开（Show Sidebar）图标<br>1. 进入个人设置页面（Personal Settings）<br>2. 找到侧边栏宽度（sidebar width）相关选项<br>3. 调整宽度值或拖动宽度滑块<br>4. 保存设置<br>1. 在 Dashboard 页面查看侧边栏<br>2. 确认侧边栏处于展开状态<br>3. 点击侧边栏顶部的 "Hide Sidebar" 按钮<br>1. 确认侧边栏处于折叠状态<br>2. 点击 "Show Sidebar" 按钮 | 1. 图标可见<br>2. 侧边栏向左收起，主内容区域宽度扩展填满；图标变为展开（Show Sidebar）状态<br>1. 展开图标可见<br>2. 侧边栏从左侧重新滑出展开，主内容区域相应收窄；图标恢复为折叠（Hide Sidebar）状态<br>1. 设置页面正常加载<br>2. 侧边栏宽度选项可见<br>3. 宽度调整实时预览或保存后生效<br>4. 返回看板页面，侧边栏按新宽度显示<br>1. 侧边栏正常显示，宽度约为 1/4 屏幕<br>2. 侧边栏展开<br>3. 侧边栏折叠隐藏，仅显示 "Show Sidebar" 按钮，主内容区宽度扩展至全屏<br>1. 侧边栏折叠，仅显示展开按钮<br>2. 侧边栏展开显示，按钮变为 "Hide Sidebar" | `docs/For_Users/sidebar.md#bar and arrow icon`: "You can show/hide the sidebar using the bar and arrow icon in the top-left corner, left of 4ga Boards logo."<br>`docs/For_Users/sidebar.md#personal settings`: "You can change sidebar width inside personal settings."<br>`依据通用经验`: 重复操作/状态保持为通用边界场景<br>`依据通用经验`: 状态持久化、跨页面保持 |
| 折叠/展开侧边栏_反向 | sidebar | - 当前页面显示侧边栏 - 用户已登录 用户已登录系统，侧边栏处于可见（展开）状态 | 1. 将侧边栏折叠<br>2. 再次连续多次点击折叠按钮（Hide Sidebar）<br>1. 折叠侧边栏<br>2. 点击主内容区的项目或看板链接进行页面跳转<br>1. 折叠侧边栏<br>2. 刷新浏览器页面 | 1. 侧边栏收起<br>2. 侧边栏保持收起状态，无异常抖动或报错<br>1. 侧边栏折叠<br>2. 页面跳转后，侧边栏仍保持折叠状态<br>1. 侧边栏折叠<br>2. 页面重新加载后，侧边栏仍保持折叠状态 | `docs/For_Users/sidebar.md#bar and arrow icon`: "You can show/hide the sidebar using the bar and arrow icon in the top-left corner, left of 4ga Boards logo."<br>`docs/For_Users/sidebar.md#personal settings`: "You can change sidebar width inside personal settings."<br>`依据通用经验`: 重复操作/状态保持为通用边界场景<br>`依据通用经验`: 状态持久化、跨页面保持 |
