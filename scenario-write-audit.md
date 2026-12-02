# 用例文档读写审计

审阅了 `data/scenarios` 中可由项目解析器运行的 **177 份场景文档、1526 条用例**。下表按整份文档归类，写入类的用例数含同一文档中可能只读的用例。

| 分类 | 文档数 | 用例数 | 判定口径 |
| --- | ---: | ---: | --- |
| 只读或仅操作页面 | 27 | 216 | 文档本身只导航、查看、筛选或改变浏览器内的临时状态。按已有测试数据执行。 |
| 测试准备会写 | 10 | 84 | 功能本身是查看或导航，文档中的至少一条用例要求先准备或改变数据。原样执行完整文档仍涉及写入。 |
| 功能执行会写 | 131 | 1151 | 至少一条用例会提交业务写入、修改服务端偏好或会话，或向外部系统发出有副作用的请求。 |
| 待核验 | 9 | 75 | 文档允许多种行为或证据不足，需要观察实际的网络请求或状态变化。 |

## 审计口径

- 已有数据的要求列在「前置依赖」。只有测试环境缺少这些数据且本轮负责补齐时，才需要为补数计入写入。已有数据若须在断言期间保持稳定，仍需要协调对该范围的访问。
- 普通浏览器登录按框架会话管理处理。登录、登出、会话失效等本身是测试目标时，按对应场景记录。仅下载到浏览器、调整浏览器本地状态或打开页面属于只读。
- 结果以 Markdown 步骤、预期及文档自带的实测证据为依据，未重新运行应用。范围包含原文里的边界用例及跨会话操作。
- 场景清单与实际文件一一对应。清单的到期日筛选文档标了 10 条，解析器实际读到 11 条，汇总采用实际计数。另有一份嵌套的执行报告没有用例列表，未计入。

## 只读或仅操作页面（27 份）

| 场景文档 | 用例数 | 写入或判定依据 | 前置依赖 |
| --- | ---: | --- | --- |
| [fc-account-password-toggle-visibility](data/scenarios/account/fc-account-password-toggle-visibility.md) | 9 | 查看、导航或浏览器内操作 | — |
| [fc-admin-users-filter](data/scenarios/admin/fc-admin-users-filter.md) | 12 | 查看、导航或浏览器内操作 | 管理员；多用户、可匹配的姓名或邮箱 |
| [fc-admin-users-list](data/scenarios/admin/fc-admin-users-list.md) | 11 | 查看、导航或浏览器内操作 | 管理员与普通账号；单用户实例和多用户数据 |
| [fc-admin-users-pagination](data/scenarios/admin/fc-admin-users-pagination.md) | 14 | 查看、导航或浏览器内操作 | 管理员；满足单页、多页的两套用户数据 |
| [fc-board-filter-any-match](data/scenarios/board/fc-board-filter-any-match.md) | 8 | 查看、导航或浏览器内操作 | 有多种成员与标签组合且交并集不同的卡片 |
| [fc-board-filter-due-date](data/scenarios/board/fc-board-filter-due-date.md) | 11 | 查看、导航或浏览器内操作 | 不同日期到期的卡片及子任务；时区边界 |
| [fc-board-filter-labels](data/scenarios/board/fc-board-filter-labels.md) | 9 | 查看、导航或浏览器内操作 | 多个标签及带标签、不带标签的卡片 |
| [fc-board-filter-members](data/scenarios/board/fc-board-filter-members.md) | 9 | 查看、导航或浏览器内操作 | 已分配及未分配的卡片，另有未分配到卡片的成员 |
| [fc-board-filter-notifications](data/scenarios/board/fc-board-filter-notifications.md) | 7 | 查看、导航或浏览器内操作 | 有未读、仅已读及无关联通知的账号和看板 |
| [fc-board-menu-activity](data/scenarios/board/fc-board-menu-activity.md) | 8 | 查看、导航或浏览器内操作 | 有多页、多种活动及无活动的看板；角色权限 |
| [fc-card-attachment-toggle](data/scenarios/card/fc-card-attachment-toggle.md) | 7 | 查看、导航或浏览器内操作 | 有附件及无附件的卡片 |
| [fc-card-comment-toggle](data/scenarios/card/fc-card-comment-toggle.md) | 7 | 查看、导航或浏览器内操作 | 有评论及无评论的卡片 |
| [fc-card-description-toggle](data/scenarios/card/fc-card-description-toggle.md) | 7 | 查看、导航或浏览器内操作 | 有描述及无描述的卡片 |
| [fu-board-export-csv](data/scenarios/for_users/fu-board-export-csv.md) | 7 | 查看、导航或浏览器内操作 | 普通、空、大量卡片及可筛选看板，Viewer 账号；下载仅写本地文件 |
| [fu-board-filter-label](data/scenarios/for_users/fu-board-filter-label.md) | 8 | 查看、导航或浏览器内操作 | 多标签及已贴标签卡片、未使用标签、无标签看板 |
| [fu-board-filter-member](data/scenarios/for_users/fu-board-filter-member.md) | 8 | 查看、导航或浏览器内操作 | 多成员及已分配卡片；有成员但无分配、无成员看板 |
| [fu-board-view-members](data/scenarios/for_users/fu-board-view-members.md) | 3 | 查看、导航或浏览器内操作 | 有成员的看板及有成员分配的卡片 |
| [fu-card-comment-view](data/scenarios/for_users/fu-card-comment-view.md) | 3 | 查看、导航或浏览器内操作 | 现有卡片，包含长评论及数量足以触发分页或懒加载的评论 |
| [fu-card-description-toggle](data/scenarios/for_users/fu-card-description-toggle.md) | 9 | 查看、导航或浏览器内操作 | 有描述及无描述的卡片；其他区块按需有任务、附件或评论 |
| [fu-list-pan-board](data/scenarios/for_users/fu-list-pan-board.md) | 8 | 查看、导航或浏览器内操作 | 列表横向溢出的看板、列表少的看板 |
| [fu-list-scroll-cards](data/scenarios/for_users/fu-list-scroll-cards.md) | 5 | 查看、导航或浏览器内操作 | 含足够卡片可滚动、少量卡片及空列表 |
| [fu-project-access-dashboard](data/scenarios/for_users/fu-project-access-dashboard.md) | 6 | 查看、导航或浏览器内操作 | 多个可访问项目及无项目权限账号 |
| [fu-settings-about-links](data/scenarios/for_users/fu-settings-about-links.md) | 7 | 查看、导航或浏览器内操作 | 相关站点；弱网或离线条件 |
| [fu-settings-about-version](data/scenarios/for_users/fu-settings-about-version.md) | 5 | 查看、导航或浏览器内操作 | 版本服务；弱网或离线条件 |
| [fu-sidebar-filter-switch-mode](data/scenarios/for_users/fu-sidebar-filter-switch-mode.md) | 7 | 查看、导航或浏览器内操作 | 已有项目和看板 |
| [fu-sidebar-filter](data/scenarios/for_users/fu-sidebar-filter.md) | 8 | 查看、导航或浏览器内操作 | 名称可匹配及不匹配的项目或看板 |
| [readme-demo-access](data/scenarios/readme/readme-demo-access.md) | 13 | 查看、导航或浏览器内操作 | 有效已登录会话；未登录上下文与有效账号 |

## 测试准备会写（10 份）

| 场景文档 | 用例数 | 写入或判定依据 | 前置依赖 |
| --- | ---: | --- | --- |
| [fc-board-view](data/scenarios/board/fc-board-view.md) | 11 | #1 展开侧边栏项目会更新折叠状态，#9 显式新建空看板 | 可访问、不可访问、空和内容较多的看板 |
| [fu-card-copy-link](data/scenarios/for_users/fu-card-copy-link.md) | 9 | 第 4 条「卡片被删除后链接失效」明确删除已复制链接的卡片 | 现有卡片；失效验证需可删除的测试卡片 |
| [fu-project-access-sidebar](data/scenarios/for_users/fu-project-access-sidebar.md) | 6 | 查看看板前先展开项目，按 fu-sidebar-toggle-boards 会更新 isCollapsed；整栏显隐存储待核实 | 有看板的可访问项目、无项目权限账号 |
| [fu-sidebar-nav](data/scenarios/for_users/fu-sidebar-nav.md) | 7 | 导航用例先展开项目看板列表，按 fu-sidebar-toggle-boards 会更新 isCollapsed；整栏隐藏存储待核实 | 可访问项目和看板；撤权缓存用例需特定状态 |
| [fu-sidebar-toggle](data/scenarios/for_users/fu-sidebar-toggle.md) | 7 | 紧凑模式用例先修改账户偏好；显隐刷新后保持，存储位置待核实 | — |
| [gs-intro](data/scenarios/getting_started/gs-intro.md) | 10 | #7 注册新账号并自动创建教学项目、看板用于浏览 | 可访问介绍文档及教学看板；注册可用 |
| [fc-notification-open-center](data/scenarios/notification/fc-notification-open-center.md) | 11 | #3 注册新账号造无历史通知状态；#4 可选退出登录 | 有通知与无通知账号；有效会话及过期会话 |
| [fc-settings-auth-api-clients-list](data/scenarios/settings/fc-settings-auth-api-clients-list.md) | 7 | 先生成一个 API Client，再进入页面检查列表（#6） | 空列表与非空列表 |
| [fc-sidebar-nav-board](data/scenarios/sidebar/fc-sidebar-nav-board.md) | 8 | 第二会话删除或归档当前仍可见的看板，再导航（#3）；#1 展开项目下的看板列表也可能更新 isCollapsed | 可访问、不可访问和可删除的看板；#3 需要两个会话 |
| [fc-sidebar-nav-project](data/scenarios/sidebar/fc-sidebar-nav-project.md) | 8 | 创建空项目或清空已有看板；文档还允许进入空项目时自动建默认看板（#3，需验证实际行为）；若线上确有自动创建，进入空项目也属于功能写入 | 空项目、有序多看板项目及不可访问项目 |

## 功能执行会写（131 份）

| 场景文档 | 用例数 | 写入或判定依据 | 前置依赖 |
| --- | ---: | --- | --- |
| [fc-account-local-login](data/scenarios/account/fc-account-local-login.md) | 14 | 登录签发会话，可能更新最近登录时间 | 有效本地账号及边界密码账号 |
| [fc-account-logout](data/scenarios/account/fc-account-logout.md) | 7 | 服务端注销 access token 并清除会话 | 有效和可过期会话 |
| [fc-account-register](data/scenarios/account/fc-account-register.md) | 16 | 注册创建账号和默认教学项目，并建立会话 | 启用注册；可用唯一邮箱与已注册邮箱 |
| [fc-account-sso-github](data/scenarios/account/fc-account-sso-github.md) | 8 | 完成 OAuth 授权，首次创建应用账号并建立会话 | 已配置 GitHub SSO；未绑定与已绑定的测试账号 |
| [fc-account-sso-microsoft](data/scenarios/account/fc-account-sso-microsoft.md) | 8 | 完成 OAuth 授权，首次创建应用账号并建立会话 | 已配置 Microsoft SSO；未绑定与已绑定的测试账号 |
| [fc-admin-users-add](data/scenarios/admin/fc-admin-users-add.md) | 13 | 管理员新建用户 | 管理员权限；唯一邮箱与重复邮箱 |
| [fc-admin-users-edit](data/scenarios/admin/fc-admin-users-edit.md) | 13 | 保存目标用户姓名、用户名、邮箱或密码 | 管理员；可修改目标用户及重复邮箱用户 |
| [fc-admin-users-toggle-admin](data/scenarios/admin/fc-admin-users-toggle-admin.md) | 11 | 授予、撤销系统管理员权限 | 可变更的普通用户及管理员；唯一管理员边界 |
| [fc-board-menu-email-card](data/scenarios/board/fc-board-menu-email-card.md) | 7 | 发送真实邮件，应用收到后创建卡片和附件 | 已配置收信的看板地址、授权与非授权测试邮箱；未启用实例 |
| [fc-board-menu-github-connection](data/scenarios/board/fc-board-menu-github-connection.md) | 8 | 授权并保存或移除 GitHub 连接 | 项目管理者和低权限角色；可授权仓库及已连接看板 |
| [fc-board-menu-to-template](data/scenarios/board/fc-board-menu-to-template.md) | 8 | 保存模板转换 | 项目管理者、低权限角色；有数据、空看板及已转换看板 |
| [fc-board-unsubscribe](data/scenarios/board/fc-board-unsubscribe.md) | 8 | 改变当前用户的看板订阅关系 | 已订阅与未订阅的看板；可访问角色 |
| [fc-card-edit-title](data/scenarios/card/fc-card-edit-title.md) | 10 | 保存卡片标题并生成更新记录 | 有编辑权限的目标卡片 |
| [fc-card-open-detail](data/scenarios/card/fc-card-open-detail.md) | 9 | #2 通过 Ctrl+Enter 创建卡片并打开详情 | 有卡片的看板；可编卡列表与无查看权限角色 |
| [fu-board-add-member](data/scenarios/for_users/fu-board-add-member.md) | 9 | 新增看板成员关系，可能发通知 | 目标看板、未加入看板的项目成员、非项目成员及非项目管理员 |
| [fu-board-create-template](data/scenarios/for_users/fu-board-create-template.md) | 8 | 创建看板及模板预填充列表 | 可建板项目和 Simple/Kanban 模板；动态模板的空状态 |
| [fu-board-create](data/scenarios/for_users/fu-board-create.md) | 11 | 在目标项目创建看板 | 有建板权限的项目及无建板权限账号 |
| [fu-board-delete](data/scenarios/for_users/fu-board-delete.md) | 8 | 删除看板及关联数据 | 可牺牲看板、同项目其他看板和非项目管理员 |
| [fu-board-edit-settings](data/scenarios/for_users/fu-board-edit-settings.md) | 4 | 保存看板基本信息及可见性 | 可编辑看板 |
| [fu-board-import-csv](data/scenarios/for_users/fu-board-import-csv.md) | 8 | 上传并导入看板、列表和卡片 | 可建板项目；有效、空、无效、超大 CSV 及非 CSV 文件 |
| [fu-board-import-trello](data/scenarios/for_users/fu-board-import-trello.md) | 8 | 上传并导入看板、列表与卡片等 | 可建板项目；有效、空、损坏 Trello JSON、非 JSON、4ga 导出文件 |
| [fu-board-rename](data/scenarios/for_users/fu-board-rename.md) | 10 | 保存看板新名称 | 可编辑看板、用于重名的另一看板及非项目管理员 |
| [fu-board-reorder](data/scenarios/for_users/fu-board-reorder.md) | 8 | 持久化项目内看板顺序 | 多看板项目、单看板项目及非项目管理员 |
| [fu-card-add-label](data/scenarios/for_users/fu-card-add-label.md) | 10 | 创建标签及添加、移除卡片标签关联 | 卡片、一个或多个已有标签，覆盖未关联及全关联状态 |
| [fu-card-assign-member](data/scenarios/for_users/fu-card-assign-member.md) | 9 | 分配、移除卡片成员 | 卡片、一个或多个看板成员，覆盖未分配及全分配状态 |
| [fu-card-attachment-add](data/scenarios/for_users/fu-card-attachment-add.md) | 10 | 上传附件文件、添加链接附件 | 现有卡片；本地文件、图片、剪贴板内容、测试 URL |
| [fu-card-attachment-delete](data/scenarios/for_users/fu-card-attachment-delete.md) | 7 | 删除附件及清除封面，重新上传同名附件 | 含一个或多个附件、图片与同名待重传文件的测试卡片；Viewer |
| [fu-card-attachment-remove-cover](data/scenarios/for_users/fu-card-attachment-remove-cover.md) | 6 | 移除或重新设置卡片封面 | 已设图片封面的卡片、其他图片附件和无封面卡片 |
| [fu-card-attachment-set-cover](data/scenarios/for_users/fu-card-attachment-set-cover.md) | 7 | 设置、更换封面，部分用例上传附件 | 已有图片附件的卡片（切换需两张图），准备非图片与特大图片文件 |
| [fu-card-attachment-upload](data/scenarios/for_users/fu-card-attachment-upload.md) | 4 | 上传附件文件 | 现有卡片；正常、超大及不支持格式的本地文件 |
| [fu-card-checklist-add](data/scenarios/for_users/fu-card-checklist-add.md) | 3 | 保存清单和清单项 | 现有卡片 |
| [fu-card-checklist-delete](data/scenarios/for_users/fu-card-checklist-delete.md) | 3 | 删除持久化清单或清单项 | 含清单及清单项的卡片 |
| [fu-card-checklist-edit](data/scenarios/for_users/fu-card-checklist-edit.md) | 3 | 保存清单项内容、完成状态和顺序 | 含多个清单项的卡片 |
| [fu-card-colored-text](data/scenarios/for_users/fu-card-colored-text.md) | 9 | 保存彩色文本到卡片描述或评论 | 卡片；修改颜色用例需已有彩色文本 |
| [fu-card-comment-add](data/scenarios/for_users/fu-card-comment-add.md) | 9 | 提交卡片评论，可能触发订阅和提及通知 | 可评论卡片；订阅者、可提及用户、Viewer |
| [fu-card-comment-delete](data/scenarios/for_users/fu-card-comment-delete.md) | 10 | 删除卡片评论；竞争用例需另一会话先删除 | 含自己或他人评论的测试卡片（含仅一条评论）；只读成员及第二会话 |
| [fu-card-comment-edit](data/scenarios/for_users/fu-card-comment-edit.md) | 9 | 保存卡片评论编辑 | 可编辑的已有评论、他人评论及无编辑权限用户 |
| [fu-card-commit-link](data/scenarios/for_users/fu-card-commit-link.md) | 11 | 保存包含 commit 引用的描述或评论 | 现有卡片；commit URL/hash 样例 |
| [fu-card-create-bottom](data/scenarios/for_users/fu-card-create-bottom.md) | 9 | 从列表底部提交创建卡片 | 已有可写列表、同名测试卡片及 Viewer |
| [fu-card-create-label](data/scenarios/for_users/fu-card-create-label.md) | 9 | 创建项目标签并关联卡片 | 现有卡片、同名标签及无编辑权限用户 |
| [fu-card-create-menu](data/scenarios/for_users/fu-card-create-menu.md) | 9 | 从列表菜单提交创建卡片 | 已有可写列表、同名测试卡片及 Viewer |
| [fu-card-create-open](data/scenarios/for_users/fu-card-create-open.md) | 9 | 用 Enter 或 Ctrl+Enter 创建卡片 | 已有可写列表、同名测试卡片及 Viewer |
| [fu-card-dates-edit](data/scenarios/for_users/fu-card-dates-edit.md) | 4 | 保存或清除卡片起止日期 | 现有卡片；清除用例需已设日期卡片 |
| [fu-card-delete](data/scenarios/for_users/fu-card-delete.md) | 10 | 删除卡片及附件、评论等关联数据 | 普通测试卡片、含附件/评论/标签/成员的卡片及 Viewer |
| [fu-card-description-edit](data/scenarios/for_users/fu-card-description-edit.md) | 9 | 保存或清空卡片描述 | 现有卡片 |
| [fu-card-due-date](data/scenarios/for_users/fu-card-due-date.md) | 12 | 设置、修改及清除卡片到期日 | 现有卡片；编辑和清除用例需已设日期卡片 |
| [fu-card-duplicate](data/scenarios/for_users/fu-card-duplicate.md) | 9 | 复制并创建新卡片及关联数据 | 普通卡片、含标签/附件/成员的卡片、列表末尾卡片及 Viewer |
| [fu-card-edit-label](data/scenarios/for_users/fu-card-edit-label.md) | 9 | 更新共享标签名称或颜色，影响所有引用卡片 | 项目已有多个标签及引用标签的卡片；无编辑权限用户 |
| [fu-card-edit-title](data/scenarios/for_users/fu-card-edit-title.md) | 9 | 提交卡片标题变更 | 现有卡片 |
| [fu-card-issue-link](data/scenarios/for_users/fu-card-issue-link.md) | 12 | 保存包含 Issue/PR 引用的描述或评论 | 现有卡片；GitHub Issue/PR 编号与失效链接样例 |
| [fu-card-label-add](data/scenarios/for_users/fu-card-label-add.md) | 3 | 保存或移除卡片标签关联 | 卡片及已有可选标签 |
| [fu-card-member-add](data/scenarios/for_users/fu-card-member-add.md) | 4 | 增减卡片成员，启用通知时向被分配成员发通知 | 卡片及多个看板成员，另需非看板成员 |
| [fu-card-mention](data/scenarios/for_users/fu-card-mention.md) | 9 | 保存包含用户提及或链接的描述或评论 | 现有卡片；GitHub 用户链接及不存在的用户名样例 |
| [fu-card-move-cross-project](data/scenarios/for_users/fu-card-move-cross-project.md) | 10 | 跨项目、看板或列表移动卡片；失效目标用例另有删项目动作 | 源卡片与多个项目/看板/列表；无权限目标及可删除目标项目、第二会话 |
| [fu-card-move-dnd](data/scenarios/for_users/fu-card-move-dnd.md) | 10 | 拖放卡片，写入列表归属和顺序 | 多个卡片、至少两个列表（含隐藏列表）及 Viewer |
| [fu-card-move-menu](data/scenarios/for_users/fu-card-move-menu.md) | 9 | 通过菜单或详情更新卡片列表归属及位置 | 现有卡片、同看板多个列表及 Viewer |
| [fu-card-open-detail](data/scenarios/for_users/fu-card-open-detail.md) | 9 | 第 2 条通过 Ctrl+Enter 创建卡片；第 4 条在另一会话删除卡片 | 多个测试卡片、可写列表及第二会话 |
| [fu-card-subscribe](data/scenarios/for_users/fu-card-subscribe.md) | 8 | 设置卡片订阅、用户自动订阅偏好，并创建卡片 | 可查看及不可查看的卡片；通知验证按需使用第二账号 |
| [fu-card-task-add](data/scenarios/for_users/fu-card-task-add.md) | 10 | 保存新子任务 | 现有卡片及 Tasks 区域 |
| [fu-card-task-assign-member](data/scenarios/for_users/fu-card-task-assign-member.md) | 8 | 分配或取消子任务成员 | 已有子任务；可分配成员、非成员、已移除成员及只读用户 |
| [fu-card-task-delete](data/scenarios/for_users/fu-card-task-delete.md) | 7 | 删除子任务并清理成员和日期关联 | 含单个或多个子任务的卡片，部分任务有成员及到期日；只读用户 |
| [fu-card-task-due-date](data/scenarios/for_users/fu-card-task-due-date.md) | 9 | 设置、修改或清除子任务到期日 | 已有子任务；修改和清除用例需已设日期任务 |
| [fu-card-task-rename](data/scenarios/for_users/fu-card-task-rename.md) | 9 | 保存子任务名称或描述 | 含子任务的卡片 |
| [fu-card-task-toggle-complete](data/scenarios/for_users/fu-card-task-toggle-complete.md) | 8 | 更新子任务完成状态 | 含已完成与未完成任务的卡片、空卡片及只读用户 |
| [fu-card-task-toggle-visibility](data/scenarios/for_users/fu-card-task-toggle-visibility.md) | 7 | 第 3 条「切换后卡片拖拽行为」明确移动卡片到另一列表 | 有子任务和无子任务的卡片，以及可写目标列表 |
| [fu-card-timer](data/scenarios/for_users/fu-card-timer.md) | 11 | 启动、停止、保存或重置卡片计时器 | 现有卡片；暂停用例需计时器已运行 |
| [fu-list-add-card-menu](data/scenarios/for_users/fu-list-add-card-menu.md) | 7 | 通过列表创建卡片 | 已有列表和无编辑权限账号 |
| [fu-list-create](data/scenarios/for_users/fu-list-create.md) | 8 | 创建列表 | 可编辑看板、只读账号、用于重名的已有列表 |
| [fu-list-delete](data/scenarios/for_users/fu-list-delete.md) | 7 | 删除列表，可能级联删除卡片 | 空列表、有卡列表、只读账号 |
| [fu-list-move-dnd](data/scenarios/for_users/fu-list-move-dnd.md) | 7 | 拖放更新列表顺序 | 同看板至少两个列表、其他看板及项目 |
| [fu-list-rename](data/scenarios/for_users/fu-list-rename.md) | 9 | 确认保存列表新名称 | 已有列表及只读账号 |
| [fu-project-add-board](data/scenarios/for_users/fu-project-add-board.md) | 6 | 创建项目下的看板 | 可管理的项目及普通项目成员 |
| [fu-project-create](data/scenarios/for_users/fu-project-create.md) | 8 | 创建项目 | 普通账号；重名用例需已有项目 |
| [fu-settings-avatar](data/scenarios/for_users/fu-settings-avatar.md) | 8 | 上传并保存头像 | 合规、超大图片及非图片样本 |
| [fu-settings-change-password](data/scenarios/for_users/fu-settings-change-password.md) | 9 | 修改密码并验证新旧密码登录 | 可修改账号及当前密码 |
| [fu-settings-compact-sidebar](data/scenarios/for_users/fu-settings-compact-sidebar.md) | 6 | 启停并保存账户紧凑侧边栏偏好 | 用看板页面验证宽度 |
| [fu-settings-edit-email](data/scenarios/for_users/fu-settings-edit-email.md) | 8 | 更新邮箱，可能触发验证 | 当前密码；撞邮箱需另一已注册账号 |
| [fu-settings-edit-username](data/scenarios/for_users/fu-settings-edit-username.md) | 8 | 更新用户名 | 当前密码；撞名需另一已注册账号 |
| [fu-settings-language](data/scenarios/for_users/fu-settings-language.md) | 8 | 修改账户的语言及自动检测偏好，预期刷新后仍保持 | — |
| [fu-settings-name](data/scenarios/for_users/fu-settings-name.md) | 8 | 保存显示名称 | — |
| [fu-settings-org](data/scenarios/for_users/fu-settings-org.md) | 6 | 保存或清空组织名称 | — |
| [fu-settings-phone](data/scenarios/for_users/fu-settings-phone.md) | 8 | 保存或清空账户电话 | — |
| [fu-settings-subscribe-own-cards](data/scenarios/for_users/fu-settings-subscribe-own-cards.md) | 6 | 修改自动订阅偏好、创建卡片并自动添加订阅 | 可创建卡片的看板与列表 |
| [fu-sidebar-add-board](data/scenarios/for_users/fu-sidebar-add-board.md) | 6 | 创建看板；有用例先展开项目 | 有建板权限的项目、无建板权限账号 |
| [fu-sidebar-add-project](data/scenarios/for_users/fu-sidebar-add-project.md) | 6 | 创建项目 | 管理员及非管理员账号 |
| [fu-sidebar-adjust-width](data/scenarios/for_users/fu-sidebar-adjust-width.md) | 8 | 启停账户 Compact Sidebar；拖拽宽度的存储位置待核实 | — |
| [fu-sidebar-edit-board](data/scenarios/for_users/fu-sidebar-edit-board.md) | 5 | 保存看板名称或其他信息 | 可编辑看板及只读账号 |
| [fu-sidebar-edit-project](data/scenarios/for_users/fu-sidebar-edit-project.md) | 5 | 保存项目新名称 | 可编辑项目及普通成员 |
| [fu-sidebar-toggle-boards](data/scenarios/for_users/fu-sidebar-toggle-boards.md) | 20 | WebSocket PATCH 持久化 isCollapsed；另创建空项目 | 有看板项目、多项目及仅有部分看板权限的账号 |
| [gs-account-create](data/scenarios/getting_started/gs-account-create.md) | 14 | 邮箱注册并创建默认教学项目、看板与会话 | 启用或禁用注册的实例；唯一与已注册邮箱 |
| [gs-account-sso-google](data/scenarios/getting_started/gs-account-sso-google.md) | 11 | 完成 Google 授权并注册或登录；#4 禁用注册或 SSO | 已配置 SSO；已绑定及未绑定账号、白名单边界 |
| [gs-structure-concept](data/scenarios/getting_started/gs-structure-concept.md) | 11 | #6 创建空列表，#7 注册并展开侧栏项目，#10 修改列表折叠状态 | 教学看板、包含子任务的卡片、可编辑列表 |
| [fc-list-collapse](data/scenarios/list/fc-list-collapse.md) | 7 | 更新列表 is_collapsed 状态 | 展开的空列表、单卡、多卡列表及只读角色 |
| [fc-list-edit](data/scenarios/list/fc-list-edit.md) | 10 | 保存列表名称 | 有编辑权限且可重命名的目标列表 |
| [fc-list-expand](data/scenarios/list/fc-list-expand.md) | 8 | 更新列表 is_collapsed 状态 | 已折叠的空列表、单卡、多卡列表及只读角色 |
| [fc-notification-actions](data/scenarios/notification/fc-notification-actions.md) | 12 | 批量标记通知已读、删除通知 | 单条、多条、空列表及已读/未读通知数据 |
| [fc-notification-unread-popup](data/scenarios/notification/fc-notification-unread-popup.md) | 11 | #2 另一用户新建评论触发通知以验证红点；打开弹窗是否自动改通知状态须另核对 | 两名测试用户、已订阅卡片；有未读、无未读两种状态 |
| [fc-project-background-select](data/scenarios/project/fc-project-background-select.md) | 10 | 保存、切换和移除项目背景色 | 可管理项目、多看板项目、两名项目管理员及普通成员 |
| [fc-project-background-upload](data/scenarios/project/fc-project-background-upload.md) | 12 | 上传背景文件并保存项目背景 | 可管理项目；JPG、PNG、大小边界文件、非图片文件及普通成员 |
| [fc-project-delete](data/scenarios/project/fc-project-delete.md) | 10 | 删除项目及其关联数据；部分用例先创建项目 | 可丢弃的空/多看板和多卡片项目及非管理员 |
| [fc-project-managers](data/scenarios/project/fc-project-managers.md) | 10 | 添加或移除项目管理者 | 项目管理者、可添加用户、已是管理者用户与非管理者 |
| [fu-project-rename](data/scenarios/project/fu-project-rename.md) | 12 | 保存项目新名称 | 可管理项目、同名项目及非管理员 |
| [readme-test-login](data/scenarios/readme/readme-test-login.md) | 25 | 成功登录建立会话；连续失败场景可能临时锁定账号 | 已注册账号、未注册和已失效邮箱；边界密码账号 |
| [fc-settings-about-import-project](data/scenarios/settings/fc-settings-about-import-project.md) | 7 | 导入示例项目及看板（#1、#5） | 已导入和未导入两种状态 |
| [fc-settings-account-resend-verify](data/scenarios/settings/fc-settings-account-resend-verify.md) | 8 | 发送验证邮件，连续点击涉及重发状态（#1、#3） | 已验证和未验证邮箱、测试邮件服务 |
| [fc-settings-auth-generate-api-client](data/scenarios/settings/fc-settings-auth-generate-api-client.md) | 8 | 新增 API Client，空名称测试也有实际创建记录（#5、#6） | — |
| [fc-settings-preferences-default-view](data/scenarios/settings/fc-settings-preferences-default-view.md) | 9 | 保存账号默认视图（#1、#2） | 可访问看板 |
| [fc-settings-preferences-email-delivery-mode](data/scenarios/settings/fc-settings-preferences-email-delivery-mode.md) | 7 | 保存邮件投递模式（#1、#3） | 邮件通知开启与关闭两种状态 |
| [fc-settings-preferences-email-enabled](data/scenarios/settings/fc-settings-preferences-email-enabled.md) | 9 | 保存邮件通知总开关，触发通知邮件（#1、#2） | 测试邮箱，含未验证分支 |
| [fc-settings-preferences-email-skip-read](data/scenarios/settings/fc-settings-preferences-email-skip-read.md) | 9 | 保存跳过已读偏好，将通知标为已读并验证邮件（#1、#2） | 邮件通知和未读通知 |
| [fc-settings-preferences-email-types](data/scenarios/settings/fc-settings-preferences-email-types.md) | 9 | 保存邮件事件类型，触发事件以验证邮件（#1、#4） | 邮件通知已启用、可触发的事件 |
| [fc-settings-preferences-font](data/scenarios/settings/fc-settings-preferences-font.md) | 8 | 保存详情字体（#1、#3） | 可查看详情的卡片 |
| [fc-settings-preferences-hide-card-modal-activity](data/scenarios/settings/fc-settings-preferences-hide-card-modal-activity.md) | 9 | 保存隐藏卡片活动的偏好（#1、#2） | 有活动记录的卡片 |
| [fc-settings-preferences-hide-closest-due-date](data/scenarios/settings/fc-settings-preferences-hide-closest-due-date.md) | 9 | 保存隐藏最近到期日的偏好（#1、#2） | 有到期日、无到期日的卡片 |
| [fc-settings-preferences-list-view-style](data/scenarios/settings/fc-settings-preferences-list-view-style.md) | 8 | 保存列表视图样式，文档记录 WebSocket patch（#3、#5） | 可切换列表视图的看板 |
| [fc-settings-preferences-notif-types](data/scenarios/settings/fc-settings-preferences-notif-types.md) | 9 | 保存通知类型，触发事件以验证通知（#1、#4） | 可触发的通知事件 |
| [fc-settings-preferences-show-full-due-dates](data/scenarios/settings/fc-settings-preferences-show-full-due-dates.md) | 9 | 保存完整到期日显示偏好，文档记录 WebSocket patch（#1、#6） | 有和无到期日的卡片 |
| [fc-settings-preferences-subscribe-instance-notif](data/scenarios/settings/fc-settings-preferences-subscribe-instance-notif.md) | 9 | 保存实例通知订阅偏好，触发实例通知（#1、#2） | 管理员、普通账号和测试通知 |
| [fc-settings-preferences-subscribe-new-boards](data/scenarios/settings/fc-settings-preferences-subscribe-new-boards.md) | 9 | 保存自动订阅偏好，加入或新建看板触发订阅（#1、#2） | 测试账号及可新建或加入的看板 |
| [fc-settings-preferences-subscribe-new-projects](data/scenarios/settings/fc-settings-preferences-subscribe-new-projects.md) | 9 | 保存自动订阅偏好，加入或新建项目触发订阅（#1、#2） | 测试账号及可新建或加入的项目 |
| [fc-settings-preferences-subscribe-users-notif](data/scenarios/settings/fc-settings-preferences-subscribe-users-notif.md) | 9 | 保存用户通知订阅偏好，触发用户通知（#1、#2） | 管理员、普通账号和测试通知 |
| [fc-settings-preferences-suppressed-tags](data/scenarios/settings/fc-settings-preferences-suppressed-tags.md) | 11 | 保存免打扰标签，触发系统通知（#1、#7） | 可触发的带标签和不带标签测试通知 |
| [fc-settings-preferences-theme-shape](data/scenarios/settings/fc-settings-preferences-theme-shape.md) | 9 | 保存主题形状，文档记录 WebSocket patch（#4、#6） | — |
| [fc-settings-preferences-theme](data/scenarios/settings/fc-settings-preferences-theme.md) | 9 | 保存主题，文档记录 WebSocket patch（#3、#5） | — |
| [fc-settings-preferences-users-settings-style](data/scenarios/settings/fc-settings-preferences-users-settings-style.md) | 8 | 保存用户设置界面样式，文档记录 WebSocket patch（#3、#5） | — |
| [fc-sidebar-add-board](data/scenarios/sidebar/fc-sidebar-add-board.md) | 11 | 新增看板，包括从模板创建（#6、#11） | 有创建权限的项目和非空模板 |
| [fc-sidebar-edit-board](data/scenarios/sidebar/fc-sidebar-edit-board.md) | 9 | 保存看板名称、描述或背景（#1、#2、#6） | 可编辑看板、无权限账号 |
| [fc-sidebar-edit-project](data/scenarios/sidebar/fc-sidebar-edit-project.md) | 9 | 保存项目名称、描述、封面或负责人（#1、#2、#6） | 可编辑项目、无权限账号 |
| [fc-sidebar-hide-boards](data/scenarios/sidebar/fc-sidebar-hide-boards.md) | 8 | 折叠状态经 WebSocket PATCH 保存为 isCollapsed（来源依据）；空状态用例还要求创建项目（#4） | 含看板项目、空项目 |
| [fc-sidebar-hide-sidebar](data/scenarios/sidebar/fc-sidebar-hide-sidebar.md) | 8 | 在个人设置中保存侧栏宽度（#3）；单纯折叠状态的存储端待核验（#8） | — |
| [fc-sidebar-reorder-boards](data/scenarios/sidebar/fc-sidebar-reorder-boards.md) | 10 | 拖拽并保存项目内看板顺序（#1、#6、#9） | 单看板项目、多看板项目、无权限账号 |

## 待核验（9 份）

| 场景文档 | 用例数 | 写入或判定依据 | 前置依赖 |
| --- | ---: | --- | --- |
| [fc-admin-users-edit-view](data/scenarios/admin/fc-admin-users-edit-view.md) | 9 | 列可见性、列宽及排序重置的保存位置待核验 (#1–3、#6–9) | 管理员与普通账号；用户表 |
| [fc-admin-users-per-page](data/scenarios/admin/fc-admin-users-per-page.md) | 12 | 每页数量及 #5 预先隐藏列的保存位置待核验 | 管理员；25 条、超过 50 条等用户数量边界 |
| [fc-board-menu-hide-completed](data/scenarios/board/fc-board-menu-hide-completed.md) | 8 | 从 Edit Board 修改显隐，尚缺服务端或浏览器存储证据 (#1、#2、#5–8) | 有和没有 Completed 列表的看板；Viewer |
| [fc-board-switch-board-view](data/scenarios/board/fc-board-switch-board-view.md) | 8 | 切换视图返回、重进路径提示需验证视图保存位置 (#1、#2、#5) | 列表视图起始状态；空看板和 Viewer |
| [fc-board-switch-list-view](data/scenarios/board/fc-board-switch-list-view.md) | 8 | 切换视图和调整显示列的保存位置待核验 (#2、#6) | 看板视图起始状态；空看板和 Viewer |
| [fc-card-close-detail](data/scenarios/card/fc-card-close-detail.md) | 8 | #4 输入未保存描述后关闭，预期允许自动存草稿，草稿存储位置待核验 | 可编辑卡片 |
| [fu-board-github-integration](data/scenarios/for_users/fu-board-github-integration.md) | 8 | 「未登录 GitHub 时的集成」预期 OAuth 授权绑定；「打开 GitHub 集成对话框并输入仓库」实测 Not fully implemented，Save 持久化待核实 | 已有看板、项目管理员和普通成员；验证集成需隔离 GitHub 账号及仓库 |
| [fu-card-close-detail](data/scenarios/for_users/fu-card-close-detail.md) | 6 | 第 3 条「关闭时存在未保存的描述更改」允许自动保存或仅确认，需核验；description-edit 的未保存关闭用例则预期丢弃 | 可打开详情的现有卡片 |
| [fu-list-toggle-visibility](data/scenarios/for_users/fu-list-toggle-visibility.md) | 8 | 「无权限用户尝试隐藏/展开」提到可能仅本地生效，未注明 Collapse/Expand 是否写服务端 | 有卡列表、空列表及只读账号 |
