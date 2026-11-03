# RBAC权限表

<cite>
**本文引用的文件**
- [V005__rbac_schema.sql](https://github.com/voidvec/fulla/blob/master/apps/server/migrations/V005__rbac_schema.sql)
- [V006__oauth2_scopes.sql](https://github.com/voidvec/fulla/blob/master/apps/server/migrations/V006__oauth2_scopes.sql)
- [V017__multi_tenant.sql](https://github.com/voidvec/fulla/blob/master/apps/server/migrations/V017__multi_tenant.sql)
- [V023__resource_scopes.sql](https://github.com/voidvec/fulla/blob/master/apps/server/migrations/V023__resource_scopes.sql)
- [V043__rbac_permissions_seed.sql](https://github.com/voidvec/fulla/blob/master/apps/server/migrations/V043__rbac_permissions_seed.sql)
- [ADR-0014-rbac-permission-enforcement.md](https://github.com/voidvec/fulla/blob/master/docs/adr/ADR-0014-rbac-permission-enforcement.md)
- [CHANGELOG.md](https://github.com/voidvec/fulla/blob/master/CHANGELOG.md)
- [rbac-guide.md](https://github.com/voidvec/fulla/blob/master/docs/domains/rbac-guide.md)
- [data-persistence.md](https://github.com/voidvec/fulla/blob/master/docs/architecture/data-persistence.md)
- [RoleScopeAdminController.cc](https://github.com/voidvec/fulla/blob/master/libs/drogon/src/controllers/RoleScopeAdminController.cc)
- [AuthorizationService.cc](https://github.com/voidvec/fulla/blob/master/libs/oauth2/src/protocol/AuthorizationService.cc)
- [OAuth2Plugin.cc](https://github.com/voidvec/fulla/blob/master/libs/drogon/src/plugin/OAuth2Plugin.cc)
- [Roles.cc](https://github.com/voidvec/fulla/blob/master/libs/storage-postgres/src/models/Roles.cc)
</cite>

## 目录
1. [简介](#简介)
2. [项目结构](#项目结构)
3. [核心组件](#核心组件)
4. [架构总览](#架构总览)
5. [详细组件分析](#详细组件分析)
6. [依赖关系分析](#依赖关系分析)
7. [性能与缓存](#性能与缓存)
8. [故障排查指南](#故障排查指南)
9. [结论](#结论)
10. [附录](#附录)

## 简介
本文件聚焦 Fulla 的基于角色的访问控制（RBAC）权限系统，围绕角色、权限、用户角色关联、角色权限关联等核心实体展开，说明数据库设计、作用域模型、OAuth2 scopes 与 RBAC 的映射关系，以及授权决策流程、权限继承与冲突解决策略、缓存与性能优化方案。文档同时给出权限决策流程图与权限矩阵表示，便于非技术读者理解并指导工程实践。

## 项目结构
RBAC 相关能力由迁移脚本定义数据模型，服务层通过仓储与适配器接入存储，控制器暴露管理接口，OAuth2 协议层在授权时结合角色进行 scope 校验。

```mermaid
graph TB
subgraph "数据层"
A["roles 表"]
B["permissions 表"]
C["user_roles 表"]
D["role_permissions 表"]
E["oauth2_scopes 表"]
F["organizations 表"]
end
subgraph "服务与协议"
G["AuthorizationService<br/>scope 评估"]
H["StorageRoleProvider<br/>角色解析"]
I["RoleScopeAdminService<br/>管理逻辑"]
end
subgraph "控制器"
J["RoleScopeAdminController<br/>REST API"]
end
J --> I
I --> H
G --> H
H --> A
H --> C
I --> D
G --> E
A -.-> F
```

图表来源
- [V005__rbac_schema.sql:1-59](https://github.com/voidvec/fulla/blob/master/apps/server/migrations/V005__rbac_schema.sql#L1-L59)
- [V006__oauth2_scopes.sql:1-55](https://github.com/voidvec/fulla/blob/master/apps/server/migrations/V006__oauth2_scopes.sql#L1-L55)
- [V017__multi_tenant.sql:1-23](https://github.com/voidvec/fulla/blob/master/apps/server/migrations/V017__multi_tenant.sql#L1-L23)
- [AuthorizationService.cc:54-83](https://github.com/voidvec/fulla/blob/master/libs/oauth2/src/protocol/AuthorizationService.cc#L54-L83)
- [OAuth2Plugin.cc:142-162](https://github.com/voidvec/fulla/blob/master/libs/drogon/src/plugin/OAuth2Plugin.cc#L142-L162)
- [RoleScopeAdminController.cc:100-184](https://github.com/voidvec/fulla/blob/master/libs/drogon/src/controllers/RoleScopeAdminController.cc#L100-L184)

章节来源
- [V005__rbac_schema.sql:1-59](https://github.com/voidvec/fulla/blob/master/apps/server/migrations/V005__rbac_schema.sql#L1-L59)
- [V006__oauth2_scopes.sql:1-55](https://github.com/voidvec/fulla/blob/master/apps/server/migrations/V006__oauth2_scopes.sql#L1-L55)
- [V017__multi_tenant.sql:1-23](https://github.com/voidvec/fulla/blob/master/apps/server/migrations/V017__multi_tenant.sql#L1-L23)
- [RoleScopeAdminController.cc:100-184](https://github.com/voidvec/fulla/blob/master/libs/drogon/src/controllers/RoleScopeAdminController.cc#L100-L184)
- [AuthorizationService.cc:54-83](https://github.com/voidvec/fulla/blob/master/libs/oauth2/src/protocol/AuthorizationService.cc#L54-L83)
- [OAuth2Plugin.cc:142-162](https://github.com/voidvec/fulla/blob/master/libs/drogon/src/plugin/OAuth2Plugin.cc#L142-L162)

## 核心组件
- 角色表 roles：定义系统中的角色集合，如 admin、user，支持描述信息与时间戳。
- 权限表 permissions：定义细粒度能力，如 user:read、user:write、admin:access。
- 用户角色关联表 user_roles：将用户与其角色建立多对多关系，支持级联删除与索引优化。
- 角色权限关联表 role_permissions：将角色与权限建立多对多关系，支撑“角色即权限集合”的语义。
- OAuth2 scopes 表 oauth2_scopes：声明 OAuth2 范围，并可映射到角色、标记是否默认或需要管理员角色。
- 组织表 organizations：多租户上下文，用户与客户端可归属组织，为后续组织级权限提供基础。

章节来源
- [V005__rbac_schema.sql:1-59](https://github.com/voidvec/fulla/blob/master/apps/server/migrations/V005__rbac_schema.sql#L1-L59)
- [V006__oauth2_scopes.sql:1-55](https://github.com/voidvec/fulla/blob/master/apps/server/migrations/V006__oauth2_scopes.sql#L1-L55)
- [V017__multi_tenant.sql:1-23](https://github.com/voidvec/fulla/blob/master/apps/server/migrations/V017__multi_tenant.sql#L1-L23)

## 架构总览
RBAC 与 OAuth2 协同工作：
- 登录/鉴权后，系统根据 subject 解析内部用户 ID，并通过 StorageRoleProvider 获取用户角色集合。
- AuthorizationService 在 /authorize 流程中评估请求 scopes，必要时检查是否需要管理员角色，并结合用户同意记录决定最终授予范围。
- 管理端通过 RoleScopeAdminController 暴露 REST API，调用 RoleScopeAdminService 完成角色与 scope 的增删改查。

```mermaid
sequenceDiagram
participant Client as "客户端"
participant Controller as "RoleScopeAdminController"
participant Service as "RoleScopeAdminService"
participant RP as "StorageRoleProvider"
participant DB as "PostgreSQL"
Client->>Controller : "GET /api/admin/roles"
Controller->>Service : "listRoles(req)"
Service->>RP : "按条件查询角色/用户数"
RP->>DB : "JOIN users/roles/user_roles"
DB-->>RP : "结果集"
RP-->>Service : "角色列表"
Service-->>Controller : "响应"
Controller-->>Client : "JSON 列表"
```

图表来源
- [RoleScopeAdminController.cc:100-108](https://github.com/voidvec/fulla/blob/master/libs/drogon/src/controllers/RoleScopeAdminController.cc#L100-L108)
- [OAuth2Plugin.cc:142-162](https://github.com/voidvec/fulla/blob/master/libs/drogon/src/plugin/OAuth2Plugin.cc#L142-L162)

章节来源
- [RoleScopeAdminController.cc:100-184](https://github.com/voidvec/fulla/blob/master/libs/drogon/src/controllers/RoleScopeAdminController.cc#L100-L184)
- [OAuth2Plugin.cc:142-162](https://github.com/voidvec/fulla/blob/master/libs/drogon/src/plugin/OAuth2Plugin.cc#L142-L162)

## 详细组件分析

### 数据模型与关系
- roles(id, name, description, created_at, updated_at)
- permissions(id, name, description, created_at)
- user_roles(user_id, role_id, assigned_at)，主键 (user_id, role_id)
- role_permissions(role_id, permission_id)，主键 (role_id, permission_id)
- oauth2_scopes(id, name, description, mapped_role, is_default, requires_admin_role)
- organizations(id, slug, name, logo_uri, primary_color, issuer_override, created_at, updated_at)
- 多租户口径更新（v1.4.0）：users.org_id 弃用保留（成员资格经 organization_members）；
  oauth2_clients.org_id 死列已删除（V036）。组织角色（owner/admin/member）与全局 RBAC
  正交——组织 admin 不是系统 admin。

```mermaid
erDiagram
ROLES {
int id PK
varchar name UK
text description
timestamp created_at
timestamp updated_at
}
PERMISSIONS {
int id PK
varchar name UK
text description
timestamp created_at
}
USER_ROLES {
int user_id FK
int role_id FK
timestamp assigned_at
}
ROLE_PERMISSIONS {
int role_id FK
int permission_id FK
}
FULLA_SCOPES {
int id PK
varchar name UK
text description
varchar mapped_role
boolean is_default
boolean requires_admin_role
}
ORGANIZATIONS {
int id PK
varchar slug UK
varchar name
varchar logo_uri
varchar primary_color
varchar issuer_override
timestamp created_at
timestamp updated_at
}
ROLES ||--o{ USER_ROLES : "拥有"
USERS ||--o{ USER_ROLES : "被分配"
ROLES ||--o{ ROLE_PERMISSIONS : "包含"
PERMISSIONS ||--o{ ROLE_PERMISSIONS : "被包含"
FULLA_SCOPES ||--|| ROLES : "mapped_role"
ORGANIZATIONS ||--o{ USERS : "所属"
ORGANIZATIONS ||--o{ FULLA_CLIENTS : "所属"
```

图表来源
- [V005__rbac_schema.sql:1-59](https://github.com/voidvec/fulla/blob/master/apps/server/migrations/V005__rbac_schema.sql#L1-L59)
- [V006__oauth2_scopes.sql:1-55](https://github.com/voidvec/fulla/blob/master/apps/server/migrations/V006__oauth2_scopes.sql#L1-L55)
- [V017__multi_tenant.sql:1-23](https://github.com/voidvec/fulla/blob/master/apps/server/migrations/V017__multi_tenant.sql#L1-L23)

章节来源
- [V005__rbac_schema.sql:1-59](https://github.com/voidvec/fulla/blob/master/apps/server/migrations/V005__rbac_schema.sql#L1-L59)
- [V006__oauth2_scopes.sql:1-55](https://github.com/voidvec/fulla/blob/master/apps/server/migrations/V006__oauth2_scopes.sql#L1-L55)
- [V017__multi_tenant.sql:1-23](https://github.com/voidvec/fulla/blob/master/apps/server/migrations/V017__multi_tenant.sql#L1-L23)

### 三重作用域控制模型（系统级、组织级、资源级）
- 系统级：全局规则与内置角色（如 admin、user），通过 roles 与 role_permissions 统一治理；OAuth2 scopes 中的 requires_admin_role 字段体现系统级保护。
- 组织级：通过 organizations 表与 users.org_id、oauth2_clients.org_id 实现租户隔离；未来可在 role_permissions 或扩展表中加入 org_id 以限定权限作用域。
- 资源级：当前代码库未显式实现资源级 RBAC（如按具体资源实例授权），可通过扩展 role_permissions 增加资源标识与操作类型，或在业务层结合领域模型实现。

建议落地步骤：
- 在 role_permissions 或新增表中加入 org_id 列，限制角色权限的作用组织。
- 在资源访问路径中携带 org_id，并在过滤器或服务层校验资源归属。
- 对敏感资源引入细粒度权限（如 resource:read/write/delete）。

章节来源
- [V017__multi_tenant.sql:1-23](https://github.com/voidvec/fulla/blob/master/apps/server/migrations/V017__multi_tenant.sql#L1-L23)
- [V005__rbac_schema.sql:1-59](https://github.com/voidvec/fulla/blob/master/apps/server/migrations/V005__rbac_schema.sql#L1-L59)

### OAuth2 scopes 与 RBAC 的映射
- oauth2_scopes.mapped_role：将 scope 映射到角色，例如 openid/profile/email 映射到 user，admin scope 映射到 admin。
- oauth2_scopes.requires_admin_role：当请求包含此类 scope 时，需验证当前用户具备管理员角色。
- AuthorizationService.evaluateScopes：在授权流程中读取客户端允许 scope、用户同意记录，并根据 requires_admin_role 与角色提供者返回的角色集合判定有效性。

```mermaid
flowchart TD
Start(["开始"]) --> LoadClient["加载客户端配置"]
LoadClient --> CheckAdmin{"请求scopes是否需要管理员角色?"}
CheckAdmin --> |是| GetRoles["通过 StorageRoleProvider 获取用户角色"]
CheckAdmin --> |否| ConsentCheck["检查用户同意记录"]
GetRoles --> HasAdmin{"角色包含管理员?"}
HasAdmin --> |是| ConsentCheck
HasAdmin --> |否| Deny["拒绝: 缺少管理员角色"]
ConsentCheck --> ScopeValid{"scope 是否在客户端允许范围内?"}
ScopeValid --> |是| Grant["授予scope"]
ScopeValid --> |否| Reject["拒绝: 超出允许范围"]
Deny --> End(["结束"])
Reject --> End
Grant --> End
```

图表来源
- [V006__oauth2_scopes.sql:1-55](https://github.com/voidvec/fulla/blob/master/apps/server/migrations/V006__oauth2_scopes.sql#L1-L55)
- [AuthorizationService.cc:54-83](https://github.com/voidvec/fulla/blob/master/libs/oauth2/src/protocol/AuthorizationService.cc#L54-L83)
- [OAuth2Plugin.cc:142-162](https://github.com/voidvec/fulla/blob/master/libs/drogon/src/plugin/OAuth2Plugin.cc#L142-L162)

章节来源
- [V006__oauth2_scopes.sql:1-55](https://github.com/voidvec/fulla/blob/master/apps/server/migrations/V006__oauth2_scopes.sql#L1-L55)
- [AuthorizationService.cc:54-83](https://github.com/voidvec/fulla/blob/master/libs/oauth2/src/protocol/AuthorizationService.cc#L54-L83)
- [OAuth2Plugin.cc:142-162](https://github.com/voidvec/fulla/blob/master/libs/drogon/src/plugin/OAuth2Plugin.cc#L142-L162)

### 权限执行落地：ADR-0014 三门模型（v1.6.0）

> v1.6.0（P1-8）之前，`role_permissions` 是**零执行的死 schema**——没有任何业务代码读它做
> 授权决策（只有 drogon_ctl 生成的 ORM 样板引用它）。真正守门的是两条平行的
> scope 链 + HTTP 层角色门。ADR-0014 把权限重定义为"**角色可持有的资源-scope 集**"
> 并接入全部三道门。

- **语义（ADR-0014 决策 1）**：一条 `permissions` 行 = 一个角色持有某资源 scope 的权利；
  权限名**就是** V023 种下的资源 scope 名（`users:read`、`clients:write`、`audit:read`…），
  不发明新权限语法；`role_permissions` 即"该角色附带哪些资源 scope"。
- **V043 种子**（文件 [V043__rbac_permissions_seed.sql](https://github.com/voidvec/fulla/blob/master/apps/server/migrations/V043__rbac_permissions_seed.sql)；
  注意文件头注释写作 V045，系规划期编号重排的遗留，以文件名为准）：
  - 权限目录入库：V023 的 9 个 resource scope 名 + `admin` 超级权限（隐含全集）；
  - admin 角色授全量（幂等 `ON CONFLICT DO NOTHING`）——管理员行为前后逐字节一致；
  - 4 个 V005 遗留名（`user:read` / `user:write` / `user:delete` / `admin:access`）原地
    标记 `[LEGACY: retired by V045]` 退役（迁移检查 M4 禁顶层 DELETE，用 UPDATE）；
  - 诚实记录（F3）：V005 给 USER 角色播的遗留 `user:read` 行**未动**——执行层只读
    V023 形状的权限名，该行等价于无权限；升级的管理员需用新名重新授权。
- **三门执行**（ADR-0014 Erratum 2 的实测拓扑）：
  1. **链①（DB 列链）**：`oauth2_scopes.requires_admin_role` 仍是"管理类 scope"的
     分类来源（降级为 deprecated，读到 v2.0）；`ScopeDecisionEngine` 的注入谓词改为
     **权限判定**——"scope ∈ 管理类 ∧ scope ∉ 该用户经任意角色的权限并集 → invalid"；
  2. **链②（硬编码链）**：`IdentityService::scopeRequiresAdminRole` 改读 DB 加载的
     管理类集合（原字面量集删除）；`validateUserRolesForScopes` 同样做权限判定；
  3. **门③（HTTP 层）**：`AuthorizationFilter` 的 rbac_rules 条目接受
     `{"permissions": [...]}`，最具体优先匹配；兜底规则与 DEFAULT DENY 基线不变——
     没有门③，委托管理员在任何 scope 逻辑运行前就被 403。
- **解锁的能力——委托管理员**：自定义角色可授子集（如 helpdesk 只持 `users:read`：
  能列用户、其余皆拒）；两步登录路径的 scope 也经同一引擎分级（此前无过滤地签码）。
- 非目标（明确出界）：角色层级、角色→客户端绑定、org 范围角色（P1-8 后再议）、
  ABAC/通用策略引擎、ResourceScopeRegistry 映射与同意机制的改变。

章节来源
- [ADR-0014-rbac-permission-enforcement.md](https://github.com/voidvec/fulla/blob/master/docs/adr/ADR-0014-rbac-permission-enforcement.md)（决策 + Erratum 2 三门模型）
- [V043__rbac_permissions_seed.sql:1-45](https://github.com/voidvec/fulla/blob/master/apps/server/migrations/V043__rbac_permissions_seed.sql#L1-L45)
- [V023__resource_scopes.sql:1-30](https://github.com/voidvec/fulla/blob/master/apps/server/migrations/V023__resource_scopes.sql#L1-L30)
- [CHANGELOG.md](https://github.com/voidvec/fulla/blob/master/CHANGELOG.md)（v1.5.0 ADR-0014 / v1.6.0 P1-8 段）

### 权限继承、组合与冲突解决
- 继承：通过角色层次（如 admin 继承 user 的能力）可实现继承；当前 schema 未强制层级，但可通过命名约定与默认分配实现（如 admin 自动获得所有权限）。
- 组合：用户可拥有多个角色，权限为各角色权限的并集；role_permissions 的多对多关系天然支持组合。
- 冲突解决：当前未实现显式的 deny 覆盖 allow 机制；若需精细化控制，建议在 role_permissions 中引入优先级或 deny 标记，并在决策引擎中优先处理 deny。

章节来源
- [V005__rbac_schema.sql:1-59](https://github.com/voidvec/fulla/blob/master/apps/server/migrations/V005__rbac_schema.sql#L1-L59)

### 权限决策流程（API 访问）
- 登录/注册后，用户默认获得 user 角色；管理员可通过 SQL 或管理界面授予额外角色。
- 请求进入时，AuthorizationFilter 解析 Token 获取 userId，查询用户角色，匹配 rbac_rules（URL 正则 + 所需角色 OR 逻辑），决定是否放行或返回 403。

```mermaid
flowchart TD
Req["收到请求"] --> ParseToken["解析 Access Token 获取 userId"]
ParseToken --> FetchRoles["查询用户角色集合"]
FetchRoles --> MatchRule{"URL 命中 rbac_rules?"}
MatchRule --> |否| AllowPublic["放行(公开路径)"]
MatchRule --> |是| CheckRole{"用户是否具备所需角色之一?"}
CheckRole --> |是| Proceed["继续处理"]
CheckRole --> |否| Forbidden["返回 403"]
AllowPublic --> End(["结束"])
Proceed --> End
Forbidden --> End
```

图表来源
- [rbac-guide.md:41-69](https://github.com/voidvec/fulla/blob/master/docs/domains/rbac-guide.md#L41-L69)

章节来源
- [rbac-guide.md:41-69](https://github.com/voidvec/fulla/blob/master/docs/domains/rbac-guide.md#L41-L69)

### 权限矩阵表示
以下为简化示例，展示角色与权限的对应关系（实际以数据库为准）：

- V005 时代种子（v1.6.0 前的形状，现已退役标记）：
  - admin：user:read、user:write、user:delete、admin:access
  - user：user:read
- v1.6.0（V043）之后的执行口径：
  - admin：users:read、users:write、clients:read、clients:write、tokens:read、
    tokens:write、roles:read、roles:write、audit:read、admin（十个，全量）
  - 自定义角色（如 helpdesk）：任意子集（如仅 users:read）——委托管理员

使用场景：
- 前端菜单与按钮可见性控制。
- 后端接口级权限校验。
- 审计日志中记录操作主体与权限来源。

章节来源
- [V005__rbac_schema.sql:35-58](https://github.com/voidvec/fulla/blob/master/apps/server/migrations/V005__rbac_schema.sql#L35-L58)

### 管理接口与职责
- RoleScopeAdminController：提供 /api/admin/roles 与 /api/admin/scopes 的 CRUD 接口，作为薄 HTTP 适配层。
- RoleScopeAdminService：封装角色与 scope 的管理逻辑，负责数据组装与校验。
- 这些接口受认证与角色保护，确保只有授权管理员可操作。

章节来源
- [RoleScopeAdminController.cc:100-184](https://github.com/voidvec/fulla/blob/master/libs/drogon/src/controllers/RoleScopeAdminController.cc#L100-L184)

## 依赖关系分析
- 控制器依赖服务层，服务层依赖角色提供者与存储仓库。
- AuthorizationService 依赖 StorageRoleProvider 获取角色，依赖客户端与同意仓储进行 scope 评估。
- 插件初始化时将仓储与适配器装配到服务中，形成清晰的依赖注入链。

```mermaid
graph LR
Ctrl["RoleScopeAdminController"] --> Svc["RoleScopeAdminService"]
Svc --> RP["StorageRoleProvider"]
AuthSvc["AuthorizationService"] --> RP
RP --> DB["PostgreSQL"]
Plugin["OAuth2Plugin"] --> AuthSvc
Plugin --> RP
```

图表来源
- [RoleScopeAdminController.cc:100-184](https://github.com/voidvec/fulla/blob/master/libs/drogon/src/controllers/RoleScopeAdminController.cc#L100-L184)
- [AuthorizationService.cc:54-83](https://github.com/voidvec/fulla/blob/master/libs/oauth2/src/protocol/AuthorizationService.cc#L54-L83)
- [OAuth2Plugin.cc:142-162](https://github.com/voidvec/fulla/blob/master/libs/drogon/src/plugin/OAuth2Plugin.cc#L142-L162)

章节来源
- [RoleScopeAdminController.cc:100-184](https://github.com/voidvec/fulla/blob/master/libs/drogon/src/controllers/RoleScopeAdminController.cc#L100-L184)
- [AuthorizationService.cc:54-83](https://github.com/voidvec/fulla/blob/master/libs/oauth2/src/protocol/AuthorizationService.cc#L54-L83)
- [OAuth2Plugin.cc:142-162](https://github.com/voidvec/fulla/blob/master/libs/drogon/src/plugin/OAuth2Plugin.cc#L142-L162)

## 性能与缓存
- 数据库索引：user_roles、role_permissions 已建立常用索引，提升角色与权限查询效率。
- 缓存策略：
  - Redis 用于 OAuth2 相关实体的缓存（client、token、code、refresh token），TTL 自动过期。
  - 角色与权限查询可考虑在应用层加缓存（如内存 CacheMap），减少数据库压力。
- 清理机制：定期清理过期授权码与令牌，避免数据膨胀。

```mermaid
flowchart TD
Q["角色/权限查询"] --> CacheHit{"缓存命中?"}
CacheHit --> |是| ReturnCache["返回缓存结果"]
CacheHit --> |否| QueryDB["查询 PostgreSQL"]
QueryDB --> UpdateCache["写入缓存(TTL)"]
UpdateCache --> ReturnDB["返回数据库结果"]
ReturnCache --> End(["结束"])
ReturnDB --> End
```

图表来源
- [data-persistence.md:94-189](https://github.com/voidvec/fulla/blob/master/docs/architecture/data-persistence.md#L94-L189)
- [V005__rbac_schema.sql:31-34](https://github.com/voidvec/fulla/blob/master/apps/server/migrations/V005__rbac_schema.sql#L31-L34)

章节来源
- [data-persistence.md:94-189](https://github.com/voidvec/fulla/blob/master/docs/architecture/data-persistence.md#L94-L189)
- [V005__rbac_schema.sql:31-34](https://github.com/voidvec/fulla/blob/master/apps/server/migrations/V005__rbac_schema.sql#L31-L34)

## 故障排查指南
- 无法访问管理接口：
  - 确认用户具备所需角色（如 admin）。
  - 检查 rbac_rules 配置与 URL 正则匹配。
- 授权 scope 被拒绝：
  - 检查 oauth2_scopes.requires_admin_role 与用户角色是否包含管理员。
  - 检查用户同意记录是否存在且有效。
- 角色/权限查询缓慢：
  - 确认 user_roles、role_permissions 索引存在。
  - 考虑引入应用层缓存以减少数据库负载。

章节来源
- [rbac-guide.md:41-69](https://github.com/voidvec/fulla/blob/master/docs/domains/rbac-guide.md#L41-L69)
- [V006__oauth2_scopes.sql:1-55](https://github.com/voidvec/fulla/blob/master/apps/server/migrations/V006__oauth2_scopes.sql#L1-L55)
- [V005__rbac_schema.sql:31-34](https://github.com/voidvec/fulla/blob/master/apps/server/migrations/V005__rbac_schema.sql#L31-L34)

## 结论
Fulla 的 RBAC 系统以 roles、permissions、user_roles、role_permissions 为核心，结合 oauth2_scopes 的映射与 requires_admin_role 标志，实现了从系统级到组织级的权限治理基础。当前版本侧重角色与权限的集合化授权，资源级细粒度授权可通过扩展表结构与决策引擎进一步实现。配合索引与缓存策略，系统在可读性与性能上具备良好平衡。

## 附录
- 角色与权限查询示例（仅示意）：
  - 查询某角色的权限集合：通过 role_permissions JOIN permissions。
  - 查询某用户的角色集合：通过 user_roles JOIN roles。
- 参考实现位置：
  - 角色权限查询：[Roles.cc:1211-1237](https://github.com/voidvec/fulla/blob/master/libs/storage-postgres/src/models/Roles.cc#L1211-L1237)

章节来源
- [Roles.cc:1211-1237](https://github.com/voidvec/fulla/blob/master/libs/storage-postgres/src/models/Roles.cc#L1211-L1237)