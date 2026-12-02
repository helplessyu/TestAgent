# 访问相关链接（官网/GitHub等）
by: case_designer, case_prospector
功能点编码: fu-settings-about-links

## 关联功能
- 编码: fu-settings-about-links
- 模块: For Users
- 依赖前置功能点: fc-account-local-login

## 前置条件
用户已登录，且当前处于 Settings 页面的 About 板块。
用户已登录，位于 Settings > About 页面

## 用例列表

### 点击官网链接 [正向]
步骤:
1. 在 About 页面中，点击 "4ga Boards" 链接。

预期:
1. 浏览器新标签页或当前页跳转到 https://4gaboards.com。

### 点击 GitHub 链接 [正向]
步骤:
1. 在 About 页面中，点击 "GitHub" 链接。

预期:
1. 浏览器跳转到 https://github.com/RARgames/4gaBoards。

### 点击 Privacy Policy 和 Terms of Service [替代]
步骤:
1. 依次点击 Privacy Policy 和 Terms of Service 链接。

预期:
1. 分别跳转到对应的隐私政策和服务条款页面。

### 断网状态下点击链接 [负向]
步骤:
1. 断开网络连接后点击任意外部链接。

预期:
1. 浏览器显示无法访问该页面的网络错误提示。

### 点击外部链接 [正向]
步骤:
1. 在 About 页面，依次点击 Website、Documentation、Support 4ga Boards Development、GitHub、YouTube、LinkedIn、Facebook 等链接
2. 观察页面跳转行为

预期:
1. 链接在新标签页打开对应的网站
2. 原应用页面保持不动

### 点击隐私政策和条款链接 [替代]
步骤:
1. 在 About 页面，点击 "Privacy Policy" 或 "Terms of Service" 链接

预期:
1. 在新标签页打开对应的政策/条款页面

### 链接跳转异常 [边界]
步骤:
1. 在弱网或无网环境下点击外部链接

预期:
1. 新标签页加载失败，显示浏览器默认错误页

## 来源依据
- `docs/For_Users/settings.md#About`: "Section providing information about your current build version, latest available version of 4ga Boards and useful links: [4ga Boards](https://4gaboards.com), [GitHub](https://github.com/RARgames/4gaBoards), [Privacy Policy](https://4gaboards.com/privacy-policy) and [Terms of Service](https://4gaboards.com/terms-of-service)."
- `依据通用经验`: 断网场景。
- `docs/For_Users/settings.md#About`: "Links to Website, Documentation, GitHub, and other resources are available in the About section"
- `依据实测观察`: About 页面包含 Website, Documentation, Support 4ga Boards Development, GitHub, YouTube, LinkedIn, Facebook, Privacy Policy, Terms of Service 等链接

## 交付表
测试用例：

| 用例名称 | 功能模块 | 前提约束 | 执行步骤 | 预期结果 | 对应的需求内容 |
|---|---|---|---|---|---|
| 访问相关链接（官网/GitHub等）_正向 | for_users | 用户已登录，且当前处于 Settings 页面的 About 板块。 用户已登录，位于 Settings ＞ About 页面 | 1. 在 About 页面中，点击 "4ga Boards" 链接。<br>1. 在 About 页面中，点击 "GitHub" 链接。<br>1. 依次点击 Privacy Policy 和 Terms of Service 链接。<br>1. 在 About 页面，依次点击 Website、Documentation、Support 4ga Boards Development、GitHub、YouTube、LinkedIn、Facebook 等链接<br>2. 观察页面跳转行为<br>1. 在 About 页面，点击 "Privacy Policy" 或 "Terms of Service" 链接 | 1. 浏览器新标签页或当前页跳转到 https://4gaboards.com。<br>1. 浏览器跳转到 https://github.com/RARgames/4gaBoards。<br>1. 分别跳转到对应的隐私政策和服务条款页面。<br>1. 链接在新标签页打开对应的网站<br>2. 原应用页面保持不动<br>1. 在新标签页打开对应的政策/条款页面 | `docs/For_Users/settings.md#About`: "Section providing information about your current build version, latest available version of 4ga Boards and useful links: [4ga Boards](https://4gaboards.com), [GitHub](https://github.com/RARgames/4gaBoards), [Privacy Policy](https://4gaboards.com/privacy-policy) and [Terms of Service](https://4gaboards.com/terms-of-service)."<br>`docs/For_Users/settings.md#About`: "Links to Website, Documentation, GitHub, and other resources are available in the About section"<br>`依据通用经验`: 断网场景。 |
| 访问相关链接（官网/GitHub等）_反向 | for_users | 用户已登录，且当前处于 Settings 页面的 About 板块。 用户已登录，位于 Settings ＞ About 页面 | 1. 断开网络连接后点击任意外部链接。<br>1. 在弱网或无网环境下点击外部链接 | 1. 浏览器显示无法访问该页面的网络错误提示。<br>1. 新标签页加载失败，显示浏览器默认错误页 | `docs/For_Users/settings.md#About`: "Section providing information about your current build version, latest available version of 4ga Boards and useful links: [4ga Boards](https://4gaboards.com), [GitHub](https://github.com/RARgames/4gaBoards), [Privacy Policy](https://4gaboards.com/privacy-policy) and [Terms of Service](https://4gaboards.com/terms-of-service)."<br>`docs/For_Users/settings.md#About`: "Links to Website, Documentation, GitHub, and other resources are available in the About section"<br>`依据通用经验`: 断网场景。 |
