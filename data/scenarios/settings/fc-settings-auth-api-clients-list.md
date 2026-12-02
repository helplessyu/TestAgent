# 查看已生成的 API Clients
by: case_designer, case_prospector
功能点编码: fc-settings-auth-api-clients-list

## 关联功能
- 编码: fc-settings-auth-api-clients-list
- 模块: settings
- 依赖前置功能点: fc-account-local-login

## 前置条件
用户已登录系统并已进入 Settings > Authentication 页面。
用户已登录系统，至少拥有一个 API Client（已生成或待生成）。

## 用例列表

### 主流程 - 查看 API Clients 列表 [正向]
步骤:
1. 用户点击顶部用户头像下拉菜单中的 Settings
2. 在左侧边栏点击 Authentication 进入 Authentication 页面
3. 查看页面展示的 API Clients 列表区域

预期:
1. 进入 Authentication 设置页
2. 页面包含 API Clients 列表区域
3. 列表展示每个 Client 的名称、Token 尾位或创建时间等关键信息

### 直接 URL 访问查看 [替代]
步骤:
1. 用户直接访问 /settings/authentication
2. 查看 API Clients 列表区域

预期:
1. 直接进入 Authentication 页并展示 API Clients 列表

### 空列表状态 [边界]
步骤:
1. 用户首次进入 Authentication 页面且尚未生成任何 API Client

预期:
1. 列表区域显示为空状态提示，如 "No API clients yet" 或引导生成按钮
2. 页面不发生报错或白屏

### 未登录访问 [负向]
步骤:
1. 未登录用户直接访问 /settings/authentication

预期:
1. 页面被重定向至登录页，无法查看 API Clients

### 查看空 API Clients 列表 [正向]
步骤:
1. 登录系统并进入 Settings > Authentication 页面
2. 查看页面下方的 API Clients 区域

预期:
1. Authentication 页面正确加载，显示 "Edit Password" 和 "Generate API Client" 按钮
2. API Clients 区域显示 "No API Clients" 提示，列表计数为 [0]

### 查看存在 API Clients 的列表 [正向]
步骤:
1. 先生成一个 API Client
2. 再次进入或刷新 Settings > Authentication 页面
3. 查看 API Clients 区域

预期:
1. API Clients 区域显示已生成的客户端名称、创建时间等信息
2. 列表项可点击或包含删除/查看等操作入口

### 未登录查看 API Clients [负向]
步骤:
1. 在未登录状态下直接访问 /settings/authentication

预期:
1. 页面重定向至登录页，未授权用户无法查看 API Clients

## 来源依据
- `docs/For_Users/settings.md#Authentication`: "Here you can change your current password."
- `依据通用经验`: API Clients 列表为空时应给出空态提示，避免用户困惑
- `依据实测观察`: Authentication 页面展示 API Clients 区域，当前无客户端时显示 "No API Clients" 及 "[0]" 计数

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 查看已生成的 API Clients_正向 | settings | 用户已登录系统并已进入 Settings ＞ Authentication 页面。 用户已登录系统，至少拥有一个 API Client（已生成或待生成）。 | 1. 用户点击顶部用户头像下拉菜单中的 Settings<br>2. 在左侧边栏点击 Authentication 进入 Authentication 页面<br>3. 查看页面展示的 API Clients 列表区域<br>1. 用户直接访问 /settings/authentication<br>2. 查看 API Clients 列表区域<br>1. 登录系统并进入 Settings ＞ Authentication 页面<br>2. 查看页面下方的 API Clients 区域<br>1. 先生成一个 API Client<br>2. 再次进入或刷新 Settings ＞ Authentication 页面<br>3. 查看 API Clients 区域 | 1. 进入 Authentication 设置页<br>2. 页面包含 API Clients 列表区域<br>3. 列表展示每个 Client 的名称、Token 尾位或创建时间等关键信息<br>1. 直接进入 Authentication 页并展示 API Clients 列表<br>1. Authentication 页面正确加载，显示 "Edit Password" 和 "Generate API Client" 按钮<br>2. API Clients 区域显示 "No API Clients" 提示，列表计数为 [0]<br>1. API Clients 区域显示已生成的客户端名称、创建时间等信息<br>2. 列表项可点击或包含删除/查看等操作入口 | `docs/For_Users/settings.md#Authentication`: "Here you can change your current password."<br>`依据通用经验`: API Clients 列表为空时应给出空态提示，避免用户困惑 |
| 查看已生成的 API Clients_反向 | settings | 用户已登录系统并已进入 Settings ＞ Authentication 页面。 用户已登录系统，至少拥有一个 API Client（已生成或待生成）。 | 1. 用户首次进入 Authentication 页面且尚未生成任何 API Client<br>1. 未登录用户直接访问 /settings/authentication<br>1. 在未登录状态下直接访问 /settings/authentication | 1. 列表区域显示为空状态提示，如 "No API clients yet" 或引导生成按钮<br>2. 页面不发生报错或白屏<br>1. 页面被重定向至登录页，无法查看 API Clients<br>1. 页面重定向至登录页，未授权用户无法查看 API Clients | `docs/For_Users/settings.md#Authentication`: "Here you can change your current password."<br>`依据通用经验`: API Clients 列表为空时应给出空态提示，避免用户困惑 |
