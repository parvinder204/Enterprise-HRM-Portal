# Database

## Migrations
`alembic upgrade head` applies them (the backend container does this on start). For a change, edit the model, run `alembic revision --autogenerate -m "message"`, review the file, then upgrade.

## ER diagram
```mermaid
erDiagram
  employees ||--o{ departments : head_id
  departments ||--o{ departments : parent_id
  users ||--o{ announcements : author_id
  users ||--o{ audit_logs : actor_id
  users ||--o{ documents : uploaded_by
  departments ||--o{ employees : department_id
  designations ||--o{ employees : designation_id
  employees ||--o{ employees : manager_id
  users ||--o{ employees : user_id
  users ||--o{ notification_preferences : user_id
  users ||--o{ notifications : user_id
  users ||--o{ password_reset_tokens : user_id
  users ||--o{ refresh_sessions : user_id
  permissions ||--o{ role_permissions : permission_id
  roles ||--o{ role_permissions : role_id
  roles ||--o{ user_roles : role_id
  users ||--o{ user_roles : user_id
  employees ||--o{ attendance_records : employee_id
  users ||--o{ leave_requests : decided_by
  employees ||--o{ leave_requests : employee_id
  leave_types ||--o{ leave_requests : leave_type_id
  performance_cycles ||--o{ performance_goals : cycle_id
  employees ||--o{ performance_goals : employee_id
  performance_cycles ||--o{ performance_reviews : cycle_id
  employees ||--o{ performance_reviews : employee_id
  users ||--o{ performance_reviews : reviewer_id
  employees ||--o{ teams : lead_id
  employees ||--o{ teams : owner_id
  teams ||--o{ conversations : team_id
  users ||--o{ performance_metrics : author_id
  performance_goals ||--o{ performance_metrics : goal_id
  employees ||--o{ projects : manager_id
  teams ||--o{ projects : team_id
  employees ||--o{ team_members : employee_id
  teams ||--o{ team_members : team_id
  conversations ||--o{ conversation_members : conversation_id
  users ||--o{ conversation_members : user_id
  conversations ||--o{ messages : conversation_id
  users ||--o{ messages : sender_id
  employees ||--o{ project_members : employee_id
  projects ||--o{ project_members : project_id
  projects ||--o{ project_milestones : project_id
  projects ||--o{ tasks : project_id
  employees ||--o{ task_assignees : employee_id
  tasks ||--o{ task_assignees : task_id
  users ||--o{ task_comments : author_id
  tasks ||--o{ task_comments : task_id
  tasks ||--o{ task_dependencies : depends_on_id
  tasks ||--o{ task_dependencies : task_id
```

## Tables

### departments
| Column | Type | Null | Key |
|---|---|---|---|
| name | VARCHAR(100) | no | unique |
| parent_id | UUID | yes | FK departments.id |
| head_id | UUID | yes | FK employees.id |
| is_active | BOOLEAN | no |  |
| created_at | TIMESTAMP WITH TIME ZONE | no |  |
| updated_at | TIMESTAMP WITH TIME ZONE | no |  |
| id | UUID | no | PK |

### designations
| Column | Type | Null | Key |
|---|---|---|---|
| name | VARCHAR(100) | no | unique |
| is_active | BOOLEAN | no |  |
| created_at | TIMESTAMP WITH TIME ZONE | no |  |
| updated_at | TIMESTAMP WITH TIME ZONE | no |  |
| id | UUID | no | PK |

### holidays
| Column | Type | Null | Key |
|---|---|---|---|
| day | DATE | no | unique |
| name | VARCHAR(100) | no |  |
| created_at | TIMESTAMP WITH TIME ZONE | no |  |
| updated_at | TIMESTAMP WITH TIME ZONE | no |  |
| id | UUID | no | PK |

### leave_types
| Column | Type | Null | Key |
|---|---|---|---|
| name | VARCHAR(50) | no | unique |
| annual_days | INTEGER | yes |  |
| requires_hr | BOOLEAN | no |  |
| created_at | TIMESTAMP WITH TIME ZONE | no |  |
| updated_at | TIMESTAMP WITH TIME ZONE | no |  |
| id | UUID | no | PK |

### performance_cycles
| Column | Type | Null | Key |
|---|---|---|---|
| name | VARCHAR(100) | no | unique |
| start_date | DATE | no |  |
| end_date | DATE | no |  |
| rating_max | INTEGER | no |  |
| is_open | BOOLEAN | no |  |
| created_at | TIMESTAMP WITH TIME ZONE | no |  |
| updated_at | TIMESTAMP WITH TIME ZONE | no |  |
| id | UUID | no | PK |

### permissions
| Column | Type | Null | Key |
|---|---|---|---|
| name | VARCHAR(64) | no | unique |
| id | UUID | no | PK |

### roles
| Column | Type | Null | Key |
|---|---|---|---|
| name | VARCHAR(64) | no | unique |
| id | UUID | no | PK |

### users
| Column | Type | Null | Key |
|---|---|---|---|
| email | VARCHAR(254) | no | unique |
| full_name | VARCHAR(150) | no |  |
| password_hash | VARCHAR(255) | no |  |
| is_active | BOOLEAN | no |  |
| failed_attempts | INTEGER | no |  |
| locked_until | TIMESTAMP WITH TIME ZONE | yes |  |
| email_verified_at | TIMESTAMP WITH TIME ZONE | yes |  |
| created_at | TIMESTAMP WITH TIME ZONE | no |  |
| updated_at | TIMESTAMP WITH TIME ZONE | no |  |
| id | UUID | no | PK |

### announcements
| Column | Type | Null | Key |
|---|---|---|---|
| title | VARCHAR(150) | no |  |
| body | VARCHAR(4000) | no |  |
| scope | VARCHAR(12) | no |  |
| scope_id | UUID | yes |  |
| important | BOOLEAN | no |  |
| publish_at | TIMESTAMP WITH TIME ZONE | no |  |
| expires_at | TIMESTAMP WITH TIME ZONE | yes |  |
| author_id | UUID | no | FK users.id |
| notified_at | TIMESTAMP WITH TIME ZONE | yes |  |
| deleted_at | TIMESTAMP WITH TIME ZONE | yes |  |
| created_at | TIMESTAMP WITH TIME ZONE | no |  |
| updated_at | TIMESTAMP WITH TIME ZONE | no |  |
| id | UUID | no | PK |

Index: publish_at

### audit_logs
| Column | Type | Null | Key |
|---|---|---|---|
| actor_id | UUID | yes | FK users.id |
| action | VARCHAR(64) | no |  |
| resource_type | VARCHAR(64) | no |  |
| resource_id | UUID | yes |  |
| meta | JSON | no |  |
| created_at | TIMESTAMP WITH TIME ZONE | no |  |
| id | UUID | no | PK |

Index: action

Index: actor_id

Index: created_at

### documents
| Column | Type | Null | Key |
|---|---|---|---|
| owner_type | VARCHAR(20) | no |  |
| owner_id | UUID | no |  |
| category | VARCHAR(30) | no |  |
| filename | VARCHAR(200) | no |  |
| content_type | VARCHAR(100) | no |  |
| size | INTEGER | no |  |
| storage_key | VARCHAR(64) | no | unique |
| uploaded_by | UUID | no | FK users.id |
| deleted_at | TIMESTAMP WITH TIME ZONE | yes |  |
| created_at | TIMESTAMP WITH TIME ZONE | no |  |
| updated_at | TIMESTAMP WITH TIME ZONE | no |  |
| id | UUID | no | PK |

Index: owner_type, owner_id

### employees
| Column | Type | Null | Key |
|---|---|---|---|
| user_id | UUID | no | unique, FK users.id |
| employee_code | VARCHAR(30) | no | unique |
| department_id | UUID | yes | FK departments.id |
| designation_id | UUID | yes | FK designations.id |
| manager_id | UUID | yes | FK employees.id |
| employment_type | VARCHAR(20) | no |  |
| status | VARCHAR(20) | no |  |
| joining_date | DATE | no |  |
| work_location | VARCHAR(100) | yes |  |
| phone | VARCHAR(30) | yes |  |
| date_of_birth | DATE | yes |  |
| address | VARCHAR(500) | yes |  |
| emergency_contact | VARCHAR(200) | yes |  |
| salary | NUMERIC(12, 2) | yes |  |
| deleted_at | TIMESTAMP WITH TIME ZONE | yes |  |
| created_at | TIMESTAMP WITH TIME ZONE | no |  |
| updated_at | TIMESTAMP WITH TIME ZONE | no |  |
| id | UUID | no | PK |

Index: department_id

Index: designation_id

Index: manager_id

Index: status

### notification_preferences
| Column | Type | Null | Key |
|---|---|---|---|
| user_id | UUID | no | PK, FK users.id |
| category | VARCHAR(20) | no | PK |
| in_app | BOOLEAN | no |  |
| email | BOOLEAN | no |  |

### notifications
| Column | Type | Null | Key |
|---|---|---|---|
| user_id | UUID | no | FK users.id |
| category | VARCHAR(20) | no |  |
| title | VARCHAR(150) | no |  |
| body | VARCHAR(500) | no |  |
| read_at | TIMESTAMP WITH TIME ZONE | yes |  |
| dedupe_key | VARCHAR(150) | yes | unique |
| created_at | TIMESTAMP WITH TIME ZONE | no |  |
| updated_at | TIMESTAMP WITH TIME ZONE | no |  |
| id | UUID | no | PK |

Index: user_id, created_at, id

### password_reset_tokens
| Column | Type | Null | Key |
|---|---|---|---|
| used_at | TIMESTAMP WITH TIME ZONE | yes |  |
| user_id | UUID | no | FK users.id |
| token_hash | VARCHAR(64) | no | unique |
| expires_at | TIMESTAMP WITH TIME ZONE | no |  |
| id | UUID | no | PK |

Index: user_id

### refresh_sessions
| Column | Type | Null | Key |
|---|---|---|---|
| family_id | UUID | no |  |
| revoked_at | TIMESTAMP WITH TIME ZONE | yes |  |
| user_id | UUID | no | FK users.id |
| token_hash | VARCHAR(64) | no | unique |
| expires_at | TIMESTAMP WITH TIME ZONE | no |  |
| id | UUID | no | PK |

Index: family_id

Index: user_id

### role_permissions
| Column | Type | Null | Key |
|---|---|---|---|
| role_id | UUID | no | PK, FK roles.id |
| permission_id | UUID | no | PK, FK permissions.id |

### user_roles
| Column | Type | Null | Key |
|---|---|---|---|
| user_id | UUID | no | PK, FK users.id |
| role_id | UUID | no | PK, FK roles.id |

### attendance_records
| Column | Type | Null | Key |
|---|---|---|---|
| employee_id | UUID | no | FK employees.id |
| work_date | DATE | no |  |
| check_in | TIMESTAMP WITH TIME ZONE | no |  |
| check_out | TIMESTAMP WITH TIME ZONE | yes |  |
| is_late | BOOLEAN | no |  |
| left_early | BOOLEAN | no |  |
| worked_minutes | INTEGER | no |  |
| created_at | TIMESTAMP WITH TIME ZONE | no |  |
| updated_at | TIMESTAMP WITH TIME ZONE | no |  |
| id | UUID | no | PK |

Index: work_date

Unique: employee_id, work_date

### leave_requests
| Column | Type | Null | Key |
|---|---|---|---|
| employee_id | UUID | no | FK employees.id |
| leave_type_id | UUID | no | FK leave_types.id |
| start_date | DATE | no |  |
| end_date | DATE | no |  |
| days | INTEGER | no |  |
| reason | VARCHAR(500) | no |  |
| status | VARCHAR(20) | no |  |
| decided_by | UUID | yes | FK users.id |
| created_at | TIMESTAMP WITH TIME ZONE | no |  |
| updated_at | TIMESTAMP WITH TIME ZONE | no |  |
| id | UUID | no | PK |

Index: employee_id

Index: status

### performance_goals
| Column | Type | Null | Key |
|---|---|---|---|
| cycle_id | UUID | no | FK performance_cycles.id |
| employee_id | UUID | no | FK employees.id |
| title | VARCHAR(150) | no |  |
| unit | VARCHAR(30) | no |  |
| baseline | NUMERIC(14, 2) | no |  |
| target | NUMERIC(14, 2) | no |  |
| current | NUMERIC(14, 2) | no |  |
| created_at | TIMESTAMP WITH TIME ZONE | no |  |
| updated_at | TIMESTAMP WITH TIME ZONE | no |  |
| id | UUID | no | PK |

Index: cycle_id

Index: employee_id

### performance_reviews
| Column | Type | Null | Key |
|---|---|---|---|
| cycle_id | UUID | no | FK performance_cycles.id |
| employee_id | UUID | no | FK employees.id |
| status | VARCHAR(20) | no |  |
| self_rating | INTEGER | yes |  |
| self_comment | VARCHAR(3000) | yes |  |
| manager_rating | INTEGER | yes |  |
| manager_comment | VARCHAR(3000) | yes |  |
| reviewer_id | UUID | yes | FK users.id |
| created_at | TIMESTAMP WITH TIME ZONE | no |  |
| updated_at | TIMESTAMP WITH TIME ZONE | no |  |
| id | UUID | no | PK |

Index: employee_id

Unique: cycle_id, employee_id

### teams
| Column | Type | Null | Key |
|---|---|---|---|
| name | VARCHAR(100) | no | unique |
| kind | VARCHAR(10) | no |  |
| owner_id | UUID | yes | FK employees.id |
| lead_id | UUID | yes | FK employees.id |
| created_at | TIMESTAMP WITH TIME ZONE | no |  |
| updated_at | TIMESTAMP WITH TIME ZONE | no |  |
| id | UUID | no | PK |

Index: owner_id

### conversations
| Column | Type | Null | Key |
|---|---|---|---|
| kind | VARCHAR(10) | no |  |
| title | VARCHAR(100) | yes |  |
| direct_key | VARCHAR(80) | yes | unique |
| team_id | UUID | yes | unique, FK teams.id |
| created_at | TIMESTAMP WITH TIME ZONE | no |  |
| updated_at | TIMESTAMP WITH TIME ZONE | no |  |
| id | UUID | no | PK |

### performance_metrics
| Column | Type | Null | Key |
|---|---|---|---|
| goal_id | UUID | no | FK performance_goals.id |
| author_id | UUID | no | FK users.id |
| value | NUMERIC(14, 2) | no |  |
| note | VARCHAR(500) | no |  |
| created_at | TIMESTAMP WITH TIME ZONE | no |  |
| updated_at | TIMESTAMP WITH TIME ZONE | no |  |
| id | UUID | no | PK |

Index: goal_id

### projects
| Column | Type | Null | Key |
|---|---|---|---|
| name | VARCHAR(150) | no |  |
| description | VARCHAR(2000) | no |  |
| start_date | DATE | no |  |
| end_date | DATE | no |  |
| status | VARCHAR(20) | no |  |
| priority | VARCHAR(10) | no |  |
| budget | NUMERIC(14, 2) | yes |  |
| manager_id | UUID | no | FK employees.id |
| team_id | UUID | yes | FK teams.id |
| archived_at | TIMESTAMP WITH TIME ZONE | yes |  |
| created_at | TIMESTAMP WITH TIME ZONE | no |  |
| updated_at | TIMESTAMP WITH TIME ZONE | no |  |
| id | UUID | no | PK |

Index: manager_id

Index: status

### team_members
| Column | Type | Null | Key |
|---|---|---|---|
| team_id | UUID | no | PK, FK teams.id |
| employee_id | UUID | no | PK, FK employees.id |

### conversation_members
| Column | Type | Null | Key |
|---|---|---|---|
| conversation_id | UUID | no | PK, FK conversations.id |
| user_id | UUID | no | PK, FK users.id |
| last_read_at | TIMESTAMP WITH TIME ZONE | yes |  |
| last_delivered_at | TIMESTAMP WITH TIME ZONE | yes |  |

Index: user_id

### messages
| Column | Type | Null | Key |
|---|---|---|---|
| conversation_id | UUID | no | FK conversations.id |
| sender_id | UUID | no | FK users.id |
| client_id | UUID | no |  |
| body | VARCHAR(4000) | no |  |
| created_at | TIMESTAMP WITH TIME ZONE | no |  |
| updated_at | TIMESTAMP WITH TIME ZONE | no |  |
| id | UUID | no | PK |

Index: conversation_id, created_at, id

Unique: sender_id, client_id

### project_members
| Column | Type | Null | Key |
|---|---|---|---|
| project_id | UUID | no | PK, FK projects.id |
| employee_id | UUID | no | PK, FK employees.id |

### project_milestones
| Column | Type | Null | Key |
|---|---|---|---|
| project_id | UUID | no | FK projects.id |
| title | VARCHAR(150) | no |  |
| due_date | DATE | no |  |
| done | BOOLEAN | no |  |
| created_at | TIMESTAMP WITH TIME ZONE | no |  |
| updated_at | TIMESTAMP WITH TIME ZONE | no |  |
| id | UUID | no | PK |

Index: project_id

### tasks
| Column | Type | Null | Key |
|---|---|---|---|
| project_id | UUID | no | FK projects.id |
| title | VARCHAR(150) | no |  |
| description | VARCHAR(2000) | no |  |
| status | VARCHAR(20) | no |  |
| priority | VARCHAR(10) | no |  |
| due_date | DATE | yes |  |
| progress | INTEGER | no |  |
| created_at | TIMESTAMP WITH TIME ZONE | no |  |
| updated_at | TIMESTAMP WITH TIME ZONE | no |  |
| id | UUID | no | PK |

Index: due_date

Index: project_id

Index: status

### task_assignees
| Column | Type | Null | Key |
|---|---|---|---|
| task_id | UUID | no | PK, FK tasks.id |
| employee_id | UUID | no | PK, FK employees.id |

### task_comments
| Column | Type | Null | Key |
|---|---|---|---|
| task_id | UUID | no | FK tasks.id |
| author_id | UUID | no | FK users.id |
| body | VARCHAR(2000) | no |  |
| created_at | TIMESTAMP WITH TIME ZONE | no |  |
| updated_at | TIMESTAMP WITH TIME ZONE | no |  |
| id | UUID | no | PK |

Index: task_id

### task_dependencies
| Column | Type | Null | Key |
|---|---|---|---|
| task_id | UUID | no | PK, FK tasks.id |
| depends_on_id | UUID | no | PK, FK tasks.id |
