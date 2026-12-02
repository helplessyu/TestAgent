# 导入 Getting Started 项目
by: case_designer, case_prospector
功能点编码: fc-settings-about-import-project

## 关联功能
- 编码: fc-settings-about-import-project
- 模块: settings
- 依赖前置功能点: fc-account-local-login, fu-project-create

## 前置条件
用户已登录系统并已进入 Settings / About 页面。
用户已登录系统，且当前账户下尚未导入 Getting Started 项目。

## 用例列表

### 主流程 - 导入项目 [正向]
步骤:
1. 用户点击顶部用户头像下拉菜单中的 Settings
2. 在左侧边栏点击 About 进入 About 页面
3. 点击 Import Getting Started Project 按钮
4. 等待导入完成提示

预期:
1. 页面跳转至 About 设置页
2. 按钮可点击，系统开始导入
3. 导入完成后提示成功
4. 侧边栏项目列表中出现 Getting Started 项目

### 直接 URL 访问后导入 [替代]
步骤:
1. 用户在浏览器地址栏直接输入 /settings/about 并访问
2. 点击 Import Getting Started Project 按钮

预期:
1. 直接进入 About 设置页
2. 导入成功并提示

### 重复导入 [边界]
步骤:
1. 用户已完成一次导入，再次点击 Import Getting Started Project

预期:
1. 系统提示项目已存在或询问是否覆盖/重命名
2. 不会无提示地创建重复项目

### 未登录用户访问 [负向]
步骤:
1. 未登录用户直接访问 /settings/about
2. 尝试点击 Import Getting Started Project

预期:
1. 被重定向至登录页面，无法访问设置页

### 正常导入 Getting Started 项目 [正向]
步骤:
1. 导航至 Settings > About 页面
2. 点击页面底部的 "Import Getting Started Project" 按钮
3. 等待系统处理

预期:
1. 页面成功加载 About 内容，显示版本号、相关链接
2. 按钮点击后系统开始导入，可能显示加载状态
3. 导入成功后，Dashboard 侧边栏出现 "Getting started" 项目及看板

### 重复导入 Getting Started 项目 [边界]
步骤:
1. 在已存在 Getting started 项目的情况下，再次点击 "Import Getting Started Project" 按钮

预期:
1. 系统提示项目已存在或不允许重复导入，页面无异常崩溃

### 未登录状态下直接访问导入入口 [负向]
步骤:
1. 在未登录状态下直接访问 /settings/about 路由并尝试点击导入按钮

预期:
1. 页面重定向至登录页，未授权用户无法执行导入操作

## 来源依据
- `docs/For_Users/settings.md#About`: "Section providing information about your current build version, latest available version of 4ga Boards and useful links: 4ga Boards, GitHub, Privacy Policy and Terms of Service."
- `依据通用经验`: 重复导入应给出明确反馈，避免数据重复
- `依据实测观察`: About 页面包含 "Import Getting Started Project" 按钮，点击后触发项目导入

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 导入 Getting Started 项目_正向 | settings | 用户已登录系统并已进入 Settings / About 页面。 用户已登录系统，且当前账户下尚未导入 Getting Started 项目。 | 1. 用户点击顶部用户头像下拉菜单中的 Settings<br>2. 在左侧边栏点击 About 进入 About 页面<br>3. 点击 Import Getting Started Project 按钮<br>4. 等待导入完成提示<br>1. 用户在浏览器地址栏直接输入 /settings/about 并访问<br>2. 点击 Import Getting Started Project 按钮<br>1. 导航至 Settings ＞ About 页面<br>2. 点击页面底部的 "Import Getting Started Project" 按钮<br>3. 等待系统处理 | 1. 页面跳转至 About 设置页<br>2. 按钮可点击，系统开始导入<br>3. 导入完成后提示成功<br>4. 侧边栏项目列表中出现 Getting Started 项目<br>1. 直接进入 About 设置页<br>2. 导入成功并提示<br>1. 页面成功加载 About 内容，显示版本号、相关链接<br>2. 按钮点击后系统开始导入，可能显示加载状态<br>3. 导入成功后，Dashboard 侧边栏出现 "Getting started" 项目及看板 | `docs/For_Users/settings.md#About`: "Section providing information about your current build version, latest available version of 4ga Boards and useful links: 4ga Boards, GitHub, Privacy Policy and Terms of Service."<br>`依据通用经验`: 重复导入应给出明确反馈，避免数据重复 |
| 导入 Getting Started 项目_反向 | settings | 用户已登录系统并已进入 Settings / About 页面。 用户已登录系统，且当前账户下尚未导入 Getting Started 项目。 | 1. 用户已完成一次导入，再次点击 Import Getting Started Project<br>1. 未登录用户直接访问 /settings/about<br>2. 尝试点击 Import Getting Started Project<br>1. 在已存在 Getting started 项目的情况下，再次点击 "Import Getting Started Project" 按钮<br>1. 在未登录状态下直接访问 /settings/about 路由并尝试点击导入按钮 | 1. 系统提示项目已存在或询问是否覆盖/重命名<br>2. 不会无提示地创建重复项目<br>1. 被重定向至登录页面，无法访问设置页<br>1. 系统提示项目已存在或不允许重复导入，页面无异常崩溃<br>1. 页面重定向至登录页，未授权用户无法执行导入操作 | `docs/For_Users/settings.md#About`: "Section providing information about your current build version, latest available version of 4ga Boards and useful links: 4ga Boards, GitHub, Privacy Policy and Terms of Service."<br>`依据通用经验`: 重复导入应给出明确反馈，避免数据重复 |
