# 管理API

<cite>
**本文引用的文件**
- [apps/server/docs/api/openapi.json](https://github.com/voidvec/fulla/blob/master/apps/server/docs/api/openapi.json)
- [apps/server/openapi.yaml](https://github.com/voidvec/fulla/blob/master/apps/server/openapi.yaml)
- [libs/drogon/include/fulla/drogon/controllers/ClientAdminController.h](https://github.com/voidvec/fulla/blob/master/libs/drogon/include/fulla/drogon/controllers/ClientAdminController.h)
- [libs/drogon/src/controllers/ClientAdminController.cc](https://github.com/voidvec/fulla/blob/master/libs/drogon/src/controllers/ClientAdminController.cc)
- [libs/drogon/include/fulla/drogon/admin/ClientManagementService.h](https://github.com/voidvec/fulla/blob/master/libs/drogon/include/fulla/drogon/admin/ClientManagementService.h)
- [libs/drogon/include/fulla/drogon/controllers/UserAdminController.h](https://github.com/voidvec/fulla/blob/master/libs/drogon/include/fulla/drogon/controllers/UserAdminController.h)
- [libs/drogon/src/controllers/UserAdminController.cc](https://github.com/voidvec/fulla/blob/master/libs/drogon/src/controllers/UserAdminController.cc)
- [libs/drogon/include/fulla/drogon/admin/UserAdminService.h](https://github.com/voidvec/fulla/blob/master/libs/drogon/include/fulla/drogon/admin/UserAdminService.h)
- [libs/drogon/include/fulla/drogon/controllers/RoleScopeAdminController.h](https://github.com/voidvec/fulla/blob/master/libs/drogon/include/fulla/drogon/controllers/RoleScopeAdminController.h)
- [libs/drogon/src/controllers/RoleScopeAdminController.cc](https://github.com/voidvec/fulla/blob/master/libs/drogon/src/controllers/RoleScopeAdminController.cc)
- [libs/drogon/include/fulla/drogon/admin/RoleScopeAdminService.h](https://github.com/voidvec/fulla/blob/master/libs/drogon/include/fulla/drogon/admin/RoleScopeAdminService.h)
- [libs/drogon/include/fulla/drogon/controllers/TokenAdminController.h](https://github.com/voidvec/fulla/blob/master/libs/drogon/include/fulla/drogon/controllers/TokenAdminController.h)
- [libs/drogon/include/fulla/drogon/admin/TokenManagementService.h](https://github.com/voidvec/fulla/blob/master/libs/drogon/include/fulla/drogon/admin/TokenManagementService.h)
- [libs/drogon/include/fulla/drogon/controllers/AuditController.h](https://github.com/voidvec/fulla/blob/master/libs/drogon/include/fulla/drogon/controllers/AuditController.h)
- [libs/drogon/include/fulla/drogon/admin/AuditService.h](https://github.com/voidvec/fulla/blob/master/libs/drogon/include/fulla/drogon/admin/AuditService.h)
- [tests/integration/admin/AdminClientApiHttpTest.cc](https://github.com/voidvec/fulla/blob/master/tests/integration/admin/AdminClientApiHttpTest.cc)
- [tests/integration/admin/AdminUserApiHttpTest.cc](https://github.com/voidvec/fulla/blob/master/tests/integration/admin/AdminUserApiHttpTest.cc)
- [tests/integration/admin/AdminRoleScopeApiHttpTest.cc](https://github.com/voidvec/fulla/blob/master/tests/integration/admin/AdminRoleScopeApiHttpTest.cc)
- [tests/integration/admin/AdminAuditApiHttpTest.cc](https://github.com/voidvec/fulla/blob/master/tests/integration/admin/AdminAuditApiHttpTest.cc)
- [tests/integration/admin/AdminTokenApiHttpTest.cc](https://github.com/voidvec/fulla/blob/master/tests/integration/admin/AdminTokenApiHttpTest.cc)
- [docs/history/PRD/production_hardening_p1_tasks.md](https://fulla.dev/docs/intro)
- [CHANGELOG.md](https://github.com/voidvec/fulla/blob/master/CHANGELOG.md)
- [docs/adr/ADR-0014-rbac-permission-enforcement.md](https://github.com/voidvec/fulla/blob/master/docs/adr/ADR-0014-rbac-permission-enforcement.md)
- [EmailTemplateAdminController.cc](https://github.com/voidvec/fulla/blob/master/libs/drogon/src/controllers/EmailTemplateAdminController.cc)
- [OAuth2CleanupService.h](https://github.com/voidvec/fulla/blob/master/libs/drogon/include/fulla/drogon/plugin/OAuth2CleanupService.h)
</cite>

## 目录
1. [简介](#简介)
2. [项目结构](#项目结构)
3. [核心组件](#核心组件)
4. [架构总览](#架构总览)
5. [详细组件分析](#详细组件分析)
6. [依赖关系分析](#依赖关系分析)
7. [性能考虑](#性能考虑)
8. [故障排查指南](#故障排查指南)
9. [结论](#结论)
10. [附录](#附录)

## 简介
本参考文档面向管理员与集成方，系统化说明 Fulla 的管理端 API，覆盖客户端管理、用户管理、角色与权限范围（Scope）管理、令牌管理与审计日志等。所有管理端点均受统一鉴权过滤器保护，要求具备管理员权限；支持分页查询、批量撤销等操作；提供一致的请求/响应结构与错误处理约定。

## 项目结构
管理端 API 采用“控制器 + 服务”的分层设计：
- 控制器：负责路由注册、参数解析与调用服务。
- 服务：封装业务逻辑与数据访问（通过 ORM Mapper/Criteria）。
- OpenAPI：集中描述接口契约与安全方案。

```mermaid
graph TB
subgraph "HTTP层"
CAC["ClientAdminController"]
UAC["UserAdminController"]
RSAC["RoleScopeAdminController"]
TAC["TokenAdminController"]
AUD["AuditController"]
end
subgraph "服务层"
CMS["ClientManagementService"]
UAS["UserAdminService"]
RAS["RoleScopeAdminService"]
TAS["TokenManagementService"]
AS["AuditService"]
end
CAC --> CMS
UAC --> UAS
RSAC --> RAS
TAC --> TAS
AUD --> AS
```

图表来源
- [libs/drogon/include/fulla/drogon/controllers/ClientAdminController.h:15-41](https://github.com/voidvec/fulla/blob/master/libs/drogon/include/fulla/drogon/controllers/ClientAdminController.h#L15-L41)
- [libs/drogon/include/fulla/drogon/controllers/UserAdminController.h:14-44](https://github.com/voidvec/fulla/blob/master/libs/drogon/include/fulla/drogon/controllers/UserAdminController.h#L14-L44)
- [libs/drogon/include/fulla/drogon/controllers/RoleScopeAdminController.h:14-67](https://github.com/voidvec/fulla/blob/master/libs/drogon/include/fulla/drogon/controllers/RoleScopeAdminController.h#L14-L67)
- [libs/drogon/include/fulla/drogon/controllers/TokenAdminController.h:14-42](https://github.com/voidvec/fulla/blob/master/libs/drogon/include/fulla/drogon/controllers/TokenAdminController.h#L14-L42)
- [libs/drogon/include/fulla/drogon/controllers/AuditController.h:16-39](https://github.com/voidvec/fulla/blob/master/libs/drogon/include/fulla/drogon/controllers/AuditController.h#L16-L39)

章节来源
- [apps/server/docs/api/openapi.json:142-771](https://github.com/voidvec/fulla/blob/master/apps/server/docs/api/openapi.json#L142-L771)
- [apps/server/openapi.yaml:72-800](https://github.com/voidvec/fulla/blob/master/apps/server/openapi.yaml#L72-L800)

## 核心组件
- 客户端管理：CRUD 与 Scope 分配、密钥重置。
- 用户管理：分页列表、详情、启用/禁用、角色分配。
- 角色与权限范围：CRUD 与内置保护。
- 令牌管理：列表、按客户端/用户批量撤销、按前缀撤销、OIDC 密钥信息。
- 审计与仪表盘：分页审计日志、统计概览。

章节来源
- [libs/drogon/include/fulla/drogon/admin/ClientManagementService.h:45-91](https://github.com/voidvec/fulla/blob/master/libs/drogon/include/fulla/drogon/admin/ClientManagementService.h#L45-L91)
- [libs/drogon/include/fulla/drogon/admin/UserAdminService.h:31-61](https://github.com/voidvec/fulla/blob/master/libs/drogon/include/fulla/drogon/admin/UserAdminService.h#L31-L61)
- [libs/drogon/include/fulla/drogon/admin/RoleScopeAdminService.h:31-57](https://github.com/voidvec/fulla/blob/master/libs/drogon/include/fulla/drogon/admin/RoleScopeAdminService.h#L31-L57)
- [libs/drogon/include/fulla/drogon/admin/TokenManagementService.h:37-54](https://github.com/voidvec/fulla/blob/master/libs/drogon/include/fulla/drogon/admin/TokenManagementService.h#L37-L54)
- [libs/drogon/include/fulla/drogon/admin/AuditService.h:34-41](https://github.com/voidvec/fulla/blob/master/libs/drogon/include/fulla/drogon/admin/AuditService.h#L34-L41)

## 架构总览
所有管理端点挂载 AuthorizationFilter，强制 Bearer Token 认证，并通过 RBAC 规则限制为 admin 角色。

```mermaid
sequenceDiagram
participant Client as "客户端"
participant Filter as "AuthorizationFilter"
participant Controller as "管理控制器"
participant Service as "管理服务"
participant DB as "数据库"
Client->>Filter : 携带Bearer Token的请求
Filter->>Filter : 校验Token与RBAC(需admin)
alt 未授权
Filter-->>Client : 401 Unauthorized
else 已授权
Filter->>Controller : 转发请求
Controller->>Service : 执行业务逻辑
Service->>DB : 读取/写入数据
DB-->>Service : 结果
Service-->>Controller : 响应体
Controller-->>Client : JSON响应
end
```

图表来源
- [docs/history/PRD/production_hardening_p1_tasks.md:478-485](https://fulla.dev/docs/intro)
- [apps/server/openapi.yaml:27-35](https://github.com/voidvec/fulla/blob/master/apps/server/openapi.yaml#L27-L35)

## 详细组件分析

### 客户端管理 /api/admin/clients
- 列表：GET /api/admin/clients，返回分页结构 clients[] 与 total。
- 创建：POST /api/admin/clients，请求体包含 name、redirect_uris、allowed_grant_types、client_type 等字段，成功返回 201 并包含 client_id、client_secret。
- 详情：GET /api/admin/clients/{clientId}。
- 更新：PUT /api/admin/clients/{clientId}。
- 删除：DELETE /api/admin/clients/{clientId}。
- 重置密钥：POST /api/admin/clients/{clientId}/reset-secret。
- 分配/查看 Scope：GET/PUT /api/admin/clients/{clientId}/scopes。

安全与权限
- 全部需要 Bearer Token，且需 admin 角色。

分页与过滤
- 列表返回 clients 数组与 total，具体分页参数由查询实现决定（可结合通用分页参数 page/page_size 或后端约定）。

错误码
- 401：未认证或无效 Token。
- 404：资源不存在。
- 400：请求体无效。

示例（来自测试）
- 创建客户端时发送 name、redirect_uris、allowed_grant_types、client_type，返回 201 并包含 client_id/client_secret。
- 无 Token 访问返回 401；无效 Token 返回 401；删除未知 ID 返回 404。

章节来源
- [apps/server/openapi.yaml:72-241](https://github.com/voidvec/fulla/blob/master/apps/server/openapi.yaml#L72-L241)
- [apps/server/docs/api/openapi.json:142-305](https://github.com/voidvec/fulla/blob/master/apps/server/docs/api/openapi.json#L142-L305)
- [tests/integration/admin/AdminClientApiHttpTest.cc:64-166](https://github.com/voidvec/fulla/blob/master/tests/integration/admin/AdminClientApiHttpTest.cc#L64-L166)
- [libs/drogon/include/fulla/drogon/controllers/ClientAdminController.h:15-41](https://github.com/voidvec/fulla/blob/master/libs/drogon/include/fulla/drogon/controllers/ClientAdminController.h#L15-L41)
- [libs/drogon/include/fulla/drogon/admin/ClientManagementService.h:45-91](https://github.com/voidvec/fulla/blob/master/libs/drogon/include/fulla/drogon/admin/ClientManagementService.h#L45-L91)

### 用户管理 /api/admin/users
- 列表：GET /api/admin/users，分页。
- 详情：GET /api/admin/users/{userId}，返回 email、username、roles、status、locked、mfa_enabled 等。
- 更新：PUT /api/admin/users/{userId}，可更新 email、email_verified。
- 禁用：PUT /api/admin/users/{userId}/disable。
- 启用：POST /api/admin/users/{userId}/enable。
- 角色：GET/PUT /api/admin/users/{userId}/roles，获取/分配角色。

安全与权限
- 全部需要 Bearer Token，且需 admin 角色。

分页与过滤
- 列表返回分页结构（status、total 等），具体查询参数依实现而定。

错误码
- 401：未认证或无效 Token。
- 404：用户不存在。
- 400：请求体无效。

示例（来自测试）
- 禁用后启用流程：先 PUT disable 返回 200，再 POST enable 返回 200。
- 获取用户角色：GET /api/admin/users/{id}/roles 返回 roles 数组与 status。

章节来源
- [apps/server/openapi.yaml:345-561](https://github.com/voidvec/fulla/blob/master/apps/server/openapi.yaml#L345-L561)
- [apps/server/docs/api/openapi.json:624-771](https://github.com/voidvec/fulla/blob/master/apps/server/docs/api/openapi.json#L624-L771)
- [tests/integration/admin/AdminUserApiHttpTest.cc:310-347](https://github.com/voidvec/fulla/blob/master/tests/integration/admin/AdminUserApiHttpTest.cc#L310-L347)
- [libs/drogon/include/fulla/drogon/controllers/UserAdminController.h:14-44](https://github.com/voidvec/fulla/blob/master/libs/drogon/include/fulla/drogon/controllers/UserAdminController.h#L14-L44)
- [libs/drogon/include/fulla/drogon/admin/UserAdminService.h:31-61](https://github.com/voidvec/fulla/blob/master/libs/drogon/include/fulla/drogon/admin/UserAdminService.h#L31-L61)

### 角色与权限范围管理 /api/admin/roles 与 /api/admin/scopes
- 角色
  - 列表：GET /api/admin/roles，返回 roles[]、total、status。
  - 创建：POST /api/admin/roles，必填 name，可选 description。
  - 更新：PUT /api/admin/roles/{roleId}，更新 description。
  - 删除：DELETE /api/admin/roles/{roleId}，内置角色不可删除。
- 权限范围
  - 列表：GET /api/admin/scopes，返回 scopes[]、total、status。
  - 创建：POST /api/admin/scopes，必填 name，可选 is_default、mapped_role、requires_admin_role、description。
  - 更新：PUT /api/admin/scopes/{scopeId}。
  - 删除：DELETE /api/admin/scopes/{scopeId}，内置 scope 不可删除。

安全与权限
- 全部需要 Bearer Token，且需 admin 角色。

错误码
- 409：名称冲突（重复的 role/scope 名称）。
- 400：请求体无效。
- 404：资源不存在或为内置不可删除。

章节来源
- [apps/server/openapi.yaml:562-800](https://github.com/voidvec/fulla/blob/master/apps/server/openapi.yaml#L562-L800)
- [apps/server/docs/api/openapi.json:372-535](https://github.com/voidvec/fulla/blob/master/apps/server/docs/api/openapi.json#L372-L535)
- [libs/drogon/include/fulla/drogon/controllers/RoleScopeAdminController.h:14-67](https://github.com/voidvec/fulla/blob/master/libs/drogon/include/fulla/drogon/controllers/RoleScopeAdminController.h#L14-L67)
- [libs/drogon/include/fulla/drogon/admin/RoleScopeAdminService.h:31-57](https://github.com/voidvec/fulla/blob/master/libs/drogon/include/fulla/drogon/admin/RoleScopeAdminService.h#L31-L57)

### 令牌管理 /api/admin/tokens 与 OIDC 密钥
- 列表：GET /api/admin/tokens，返回活跃令牌列表。
- 撤销
  - 按客户端：POST /api/admin/tokens/revoke-by-client。
  - 按用户：POST /api/admin/tokens/revoke-by-user。
  - 按前缀：DELETE /api/admin/tokens/{tokenPrefix}。
- OIDC 密钥信息：GET /api/admin/oidc/keys。

安全与权限
- 全部需要 Bearer Token，且需 admin 角色。

错误码
- 401：未认证或无效 Token。
- 400：请求体无效。
- 404：令牌不存在。

章节来源
- [apps/server/openapi.yaml:272-344](https://github.com/voidvec/fulla/blob/master/apps/server/openapi.yaml#L272-L344)
- [apps/server/docs/api/openapi.json:536-623](https://github.com/voidvec/fulla/blob/master/apps/server/docs/api/openapi.json#L536-L623)
- [libs/drogon/include/fulla/drogon/controllers/TokenAdminController.h:14-42](https://github.com/voidvec/fulla/blob/master/libs/drogon/include/fulla/drogon/controllers/TokenAdminController.h#L14-L42)
- [libs/drogon/include/fulla/drogon/admin/TokenManagementService.h:37-54](https://github.com/voidvec/fulla/blob/master/libs/drogon/include/fulla/drogon/admin/TokenManagementService.h#L37-L54)

### 审计日志与仪表盘 /api/admin/logs 与 /api/admin/dashboard/stats
- 审计日志：GET /api/admin/logs，分页返回系统审计日志。
- 仪表盘统计：GET /api/admin/dashboard/stats，返回用户数、客户端数、活跃令牌数、失败指标等。
- 仪表盘页面：GET /api/admin/dashboard（静态欢迎页）。

安全与权限
- 全部需要 Bearer Token，且需 admin 角色。

错误码
- 401：未认证或无效 Token。

章节来源
- [apps/server/openapi.yaml:242-271](https://github.com/voidvec/fulla/blob/master/apps/server/openapi.yaml#L242-L271)
- [apps/server/docs/api/openapi.json:306-371](https://github.com/voidvec/fulla/blob/master/apps/server/docs/api/openapi.json#L306-L371)
- [libs/drogon/include/fulla/drogon/controllers/AuditController.h:16-39](https://github.com/voidvec/fulla/blob/master/libs/drogon/include/fulla/drogon/controllers/AuditController.h#L16-L39)
- [libs/drogon/include/fulla/drogon/admin/AuditService.h:34-41](https://github.com/voidvec/fulla/blob/master/libs/drogon/include/fulla/drogon/admin/AuditService.h#L34-L41)

### v1.4.0–v1.6.0 新增管理端点总览

自 wiki 快照（2026-08-25）之后，管理面新增了以下端点组（均要求 Bearer Token 并通过管理门：访问令牌须持有该路由所需的资源 scope（由 `ResourceScopeRegistry` 声明，如 `users:read`；`admin` scope 蕴含全部资源 scope；F-010/#43，authforge 序列 v1.2.0 起，不足时 403 `insufficient_scope`），HTTP 层默认要求 admin 角色，v1.6.0 起可按权限委托，见 [[API参考文档 - 管理API - 角色管理API]]）：

- **组织管理 `/api/admin/organizations*`（v1.4.0 多租户发布，v1.6.0 P1-4 #281 补全）**
  - GET/POST `/api/admin/organizations`（列表 / 创建；slug 3–50 位小写字母数字与连字符，首尾须为字母数字）
  - GET `/api/admin/organizations/{slug}`（详情）
  - PATCH `/api/admin/organizations/{slug}`（v1.6.0：编辑 name/logo_uri/primary_color，slug 不可变；审计 `org_updated`）
  - DELETE `/api/admin/organizations/{slug}`（v1.6.0：软删除，单事务封闭级联——slug 改写为 `#del-<id>` 占位、作废待定邀请与继任提名、撤销组织同意、暂停其名下客户端（未过期令牌 introspect 为 inactive）、解除成员关系；审计 `org_deleted`）
  - GET `/api/admin/organizations/{slug}/members`、DELETE `.../members/{userId}`（v1.6.0：只读成员花名册 / 移除成员；移除最后一名 owner 返回 409，须先转移所有权；审计 `org_member_removed`）
  - POST `/api/admin/organizations/{slug}/transfer-ownership`（v1.4.0：所有权兜底转移，请求体 `user_id`；目标升为 owner，原 owner 行降为 admin）
- **角色权限 `/api/admin/roles/{roleId}/permissions`（v1.6.0，ADR-0014 / P1-8 #285）**
  - GET：返回角色的权限名列表（permissions[] 字符串数组）
  - PUT：全量替换角色权限集；每个名字必须存在于权限目录（V043 播种），未知名字使整个替换失败；审计 `role_permissions_updated`，提交时失效角色-权限缓存
  - 语义与三道管理门详见 [[API参考文档 - 管理API - 角色管理API]]
- **scope-资源矩阵 GET `/api/admin/scopes/resources`（#43，authforge 序列 v1.2.0 引入，原快照未收录）**
  - 只读返回中央 `ResourceScopeRegistry` 的 (path, method) → required_scopes / implied_by 矩阵，不访问数据库
- **审计 CSV 导出 GET `/api/admin/logs/export`（v1.6.0，P1-6 #283）**
  - 过滤参数与列表端点一致（action/outcome/actor_id），外加必填时间窗 from/to（epoch 秒），除非显式 `all=true`；缺时间窗返回 400 `AUDIT_EXPORT_WINDOW_REQUIRED`
  - 行数上限 `audit.export_max_rows`（默认 500k，请求参数 `limit` 只能调低）；超限 400 `AUDIT_EXPORT_TOO_LARGE`
  - CSV 单元格做公式注入加固（前导 `=` `+` `-` `@` tab CR 加 `'` 前缀）；审计 `audit_exported`；memory 存储部署返回 404
  - 配套分区保留策略：按月分区 `audit_logs_pYYYY_MM` 整月早于 `custom_config.audit.retention_months`（0/未设 = 永久保留）即整区 DROP，DEFAULT 分区永不删除，仅 PostgreSQL 存储
- **邮件模板管理 `/api/admin/email-templates*`（v1.6.0，P1-2 #278，V040）**
  - GET `/api/admin/email-templates`：列出全部模板（template_key × locale；memory 存储部署返回 404）
  - GET/PUT `/api/admin/email-templates/{key}/{locale}`：按 key + locale（BCP47-light，如 en、zh-CN）读取 / 创建或更新模板行（subject/body_html/body_text/updated_at；PUT 必填 subject 与 body_html，审计 `email_template_updated`；无此行时 GET 返回 404 `EMAIL_TEMPLATE_NOT_FOUND`）；保存时内容策略拒绝 script/iframe/form/object/embed/base 标签、`javascript:`/`data:`/`vbscript:` URL 与 `email.allowed_link_domains` 之外的外链（`EMAIL_TEMPLATE_CONTENT_REJECTED`）；变量用 `{{name}}` 占位符，替换值由引擎做 HTML 转义；SMTP 下以 multipart/alternative（text + HTML）发送
  - POST `/api/admin/email-templates/{key}/{locale}/test-send`：请求体 `to`（必填）；以合成样例变量（不含真实用户 PII）渲染并发送测试邮件；收件人必须是管理员本人地址或在 `email.test_recipients` 白名单内（否则 403 `EMAIL_TEST_RECIPIENT_DENIED`）；滚动 24 小时按管理员配额 `email.test_send_quota_per_day`（默认 10，超限 429 `EMAIL_TEST_QUOTA_EXCEEDED`）；审计 `email_test_sent`
- **声明映射 CRUD `/api/admin/claim-mappings`（v1.6.0，P1-3 #280，V044）**
  - GET `/api/admin/claim-mappings`：列出全部映射（id/scope_name/claim_name/source_path/include_in/enabled）
  - POST：创建映射，字段 scope_name、claim_name、source_path、include_in（`id_token`/`userinfo`/`both`，默认 both）；红线：claim_name 不得为保留声明（`CLAIM_MAPPING_RESERVED_CLAIM`）、scope_name 不得为 `openid`（`CLAIM_MAPPING_FORBIDDEN_SCOPE`）、source_path 必须在白名单 `custom_attributes.<key>` / `user.display_name` 内（`CLAIM_MAPPING_INVALID_SOURCE`）
  - PUT/DELETE `/api/admin/claim-mappings/{mappingId}`：整体更新 / 删除（404 未知映射）
  - 生效面：映射声明按触发 scope 门控发布到 id_token（code + refresh 路径，轮换时重估）与 userinfo；`claims_supported` 广告已启用的映射声明

> 令牌侧的配套口径（introspection 的 `aud`/`org_id`、组织覆盖缓存）见 [[API参考文档 - 管理API - 令牌管理API]]；版本脉络与 Breaking 迁移清单见 [[版本动态]]。

章节来源
- [apps/server/openapi.yaml](https://github.com/voidvec/fulla/blob/master/apps/server/openapi.yaml)（/api/admin/claim-mappings、/api/admin/email-templates、/api/admin/logs/export、/api/admin/organizations、/api/admin/roles/{roleId}/permissions、/api/admin/scopes/resources 各路径块）
- [CHANGELOG.md](https://github.com/voidvec/fulla/blob/master/CHANGELOG.md)（[1.4.0]/[1.6.0] 段落）
- [docs/adr/ADR-0014-rbac-permission-enforcement.md](https://github.com/voidvec/fulla/blob/master/docs/adr/ADR-0014-rbac-permission-enforcement.md)
- [EmailTemplateAdminController.cc](https://github.com/voidvec/fulla/blob/master/libs/drogon/src/controllers/EmailTemplateAdminController.cc)
- [OAuth2CleanupService.h](https://github.com/voidvec/fulla/blob/master/libs/drogon/include/fulla/drogon/plugin/OAuth2CleanupService.h)（audit retention）

## 依赖关系分析
- 控制器仅做 HTTP 适配，将请求委派给对应服务。
- 服务通过 ORM Mapper/Criteria 访问数据库，避免内联 SQL。
- 所有管理端点统一挂载 AuthorizationFilter，基于 RBAC 规则限制为 admin。

```mermaid
classDiagram
class ClientAdminController {
+listClients()
+createClient()
+getClient()
+updateClient()
+deleteClient()
+resetClientSecret()
+getClientScopes()
+updateClientScopes()
}
class UserAdminController {
+listUsers()
+getUser()
+updateUser()
+disableUser()
+enableUser()
+getUserRoles()
+assignUserRoles()
}
class RoleScopeAdminController {
+listRoles()
+createRole()
+updateRole()
+deleteRole()
+listScopes()
+createScope()
+updateScope()
+deleteScope()
}
class TokenAdminController {
+listTokens()
+revokeToken()
+revokeTokensByClient()
+revokeTokensByUser()
}
class AuditController {
+listLogs()
+getDashboardStats()
+dashboard()
}
ClientAdminController --> ClientManagementService : "调用"
UserAdminController --> UserAdminService : "调用"
RoleScopeAdminController --> RoleScopeAdminService : "调用"
TokenAdminController --> TokenManagementService : "调用"
AuditController --> AuditService : "调用"
```

图表来源
- [libs/drogon/include/fulla/drogon/controllers/ClientAdminController.h:15-41](https://github.com/voidvec/fulla/blob/master/libs/drogon/include/fulla/drogon/controllers/ClientAdminController.h#L15-L41)
- [libs/drogon/include/fulla/drogon/controllers/UserAdminController.h:14-44](https://github.com/voidvec/fulla/blob/master/libs/drogon/include/fulla/drogon/controllers/UserAdminController.h#L14-L44)
- [libs/drogon/include/fulla/drogon/controllers/RoleScopeAdminController.h:14-67](https://github.com/voidvec/fulla/blob/master/libs/drogon/include/fulla/drogon/controllers/RoleScopeAdminController.h#L14-L67)
- [libs/drogon/include/fulla/drogon/controllers/TokenAdminController.h:14-42](https://github.com/voidvec/fulla/blob/master/libs/drogon/include/fulla/drogon/controllers/TokenAdminController.h#L14-L42)
- [libs/drogon/include/fulla/drogon/controllers/AuditController.h:16-39](https://github.com/voidvec/fulla/blob/master/libs/drogon/include/fulla/drogon/controllers/AuditController.h#L16-L39)

章节来源
- [docs/history/PRD/production_hardening_p1_tasks.md:478-485](https://fulla.dev/docs/intro)

## 性能考虑
- 列表接口普遍支持分页，建议合理设置 page/page_size 以避免大结果集。
- 批量撤销令牌（按客户端/用户）在高并发场景下应控制频率，必要时配合限流策略。
- 审计日志查询建议使用时间范围过滤以减少扫描量。
- 控制器与服务解耦，便于后续引入缓存或异步化优化。

[本节为通用指导，不直接分析具体文件]

## 故障排查指南
常见错误与定位要点：
- 401 Unauthorized
  - 检查是否携带有效的 Bearer Token。
  - 确认当前 Token 对应的用户具备 admin 角色。
- 404 Not Found
  - 检查路径参数是否正确（如 clientId、userId、roleId、scopeId、tokenPrefix）。
  - 确认资源是否存在或被删除。
- 400 Bad Request
  - 检查请求体字段是否符合 OpenAPI 定义（必填项、类型）。
- 409 Conflict
  - 创建角色/范围时名称冲突，更换唯一名称。

调试建议：
- 使用 OpenAPI 文档进行请求构造与校验。
- 借助集成测试用例中的请求模式作为参考（例如创建客户端、禁用/启用用户、撤销令牌等）。

章节来源
- [tests/integration/admin/AdminClientApiHttpTest.cc:87-108](https://github.com/voidvec/fulla/blob/master/tests/integration/admin/AdminClientApiHttpTest.cc#L87-L108)
- [tests/integration/admin/AdminUserApiHttpTest.cc:310-347](https://github.com/voidvec/fulla/blob/master/tests/integration/admin/AdminUserApiHttpTest.cc#L310-L347)
- [apps/server/openapi.yaml:72-800](https://github.com/voidvec/fulla/blob/master/apps/server/openapi.yaml#L72-L800)

## 结论
管理 API 以清晰的控制器-服务分层组织，统一鉴权与 RBAC 控制，提供完整的 CRUD、分页、批量操作能力。通过 OpenAPI 文档与集成测试保障契约一致性与稳定性。建议在集成时严格遵循认证与权限要求，合理使用分页与批量接口，并结合审计日志进行运维监控。

[本节为总结性内容，不直接分析具体文件]

## 附录

### 安全与最佳实践
- 始终使用 HTTPS 传输。
- 仅向可信环境暴露管理端点，并限制来源 IP。
- 定期轮换客户端密钥与管理员凭据。
- 最小权限原则：仅授予必要的 admin 角色。
- 对敏感操作（如重置密钥、批量撤销令牌）开启审计记录与告警。

[本节为通用指导，不直接分析具体文件]

### 典型使用场景
- 新应用接入：创建客户端并分配必要 Scope，验证回调地址与授权类型。
- 用户治理：分页查看用户、启用/禁用账户、调整角色。
- 令牌治理：按用户或客户端批量撤销异常会话。
- 合规审计：导出审计日志，核查敏感操作轨迹。

[本节为概念性内容，不直接分析具体文件]