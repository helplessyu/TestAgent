# 查看版本信息
by: case_designer, case_prospector
功能点编码: fu-settings-about-version

## 关联功能
- 编码: fu-settings-about-version
- 模块: For Users
- 依赖前置功能点: fc-account-local-login

## 前置条件
用户已登录，且当前处于 Settings 页面的 About 板块。
用户已登录，位于 Settings > About 页面

## 用例列表

### 查看当前构建版本 [正向]
步骤:
1. 在 About 页面中，查看 Version 字段。

预期:
1. 页面清晰显示当前部署的构建版本号（例如：v1.2.3）。

### 查看最新可用版本 [正向]
步骤:
1. 在 About 页面中，查看 Latest version 字段。

预期:
1. 页面显示当前最新的官方版本号。
2. 若当前版本非最新，通常会有提示（如更新提示，视系统实现而定）。

### 版本信息加载异常 [边界]
步骤:
1. 在弱网或服务器异常情况下打开 About 页面。

预期:
1. 版本信息可能显示为加载中、未知或默认占位符（需确认系统容错处理）。

### 查看版本号 [正向]
步骤:
1. 在 About 页面，查看 "Version" 和 "Latest version" 字段

预期:
1. 显示当前应用版本号（如 "Version: 3.3.13"）
2. 显示最新可用版本号（如 "Latest version: 3.3.13"）

### 离线时查看最新版本 [边界]
步骤:
1. 在弱网/离线环境下打开 About 页面
2. 观察 Latest version 字段

预期:
1. Latest version 可能显示为加载中或无法获取

## 来源依据
- `docs/For_Users/settings.md#About`: "Section providing information about your current build version, latest available version of 4ga Boards and useful links."
- `依据通用经验`: 弱网环境容错。
- `docs/For_Users/settings.md#About`: "The About section displays the current version and the latest available version"
- `依据实测观察`: About 页面显示 "Version: 3.3.13" 和 "Latest version: 3.3.13"

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 查看版本信息_正向 | for_users | 用户已登录，且当前处于 Settings 页面的 About 板块。 用户已登录，位于 Settings ＞ About 页面 | 1. 在 About 页面中，查看 Version 字段。<br>1. 在 About 页面中，查看 Latest version 字段。<br>1. 在 About 页面，查看 "Version" 和 "Latest version" 字段 | 1. 页面清晰显示当前部署的构建版本号（例如：v1.2.3）。<br>1. 页面显示当前最新的官方版本号。<br>2. 若当前版本非最新，通常会有提示（如更新提示，视系统实现而定）。<br>1. 显示当前应用版本号（如 "Version: 3.3.13"）<br>2. 显示最新可用版本号（如 "Latest version: 3.3.13"） | `docs/For_Users/settings.md#About`: "Section providing information about your current build version, latest available version of 4ga Boards and useful links."<br>`docs/For_Users/settings.md#About`: "The About section displays the current version and the latest available version"<br>`依据通用经验`: 弱网环境容错。 |
| 查看版本信息_反向 | for_users | 用户已登录，且当前处于 Settings 页面的 About 板块。 用户已登录，位于 Settings ＞ About 页面 | 1. 在弱网或服务器异常情况下打开 About 页面。<br>1. 在弱网/离线环境下打开 About 页面<br>2. 观察 Latest version 字段 | 1. 版本信息可能显示为加载中、未知或默认占位符（需确认系统容错处理）。<br>1. Latest version 可能显示为加载中或无法获取 | `docs/For_Users/settings.md#About`: "Section providing information about your current build version, latest available version of 4ga Boards and useful links."<br>`docs/For_Users/settings.md#About`: "The About section displays the current version and the latest available version"<br>`依据通用经验`: 弱网环境容错。 |
