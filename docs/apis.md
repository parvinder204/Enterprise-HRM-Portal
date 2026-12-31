# API

Base URL: `/api/v1`. Interactive schema: `http://localhost:8000/docs` (development).

## Authentication
`POST /auth/login` sets `access_token` and `refresh_token` (HttpOnly) and `csrf_token` cookies. Every POST, PUT, PATCH and DELETE after login must send `X-CSRF-Token` equal to the `csrf_token` cookie. On 401, call `POST /auth/refresh` once (one request at a time: reusing a rotated refresh token revokes the session), then retry.

## Conventions
- Paged lists accept `page`, `limit` (1-100), `search`, `sort_by`, `sort_order` and return `{items, pagination}`.
- Message and notification feeds accept `before` and `limit` and return `{items, next_cursor}`.
- Errors are `{"detail": ...}` with 401, 403, 404, 409, 413, 415, 422 or 429.
- "Signed in" endpoints may apply further record-level rules.

## WebSocket
`/api/v1/ws` uses the access cookie and requires `Origin` to equal `FRONTEND_URL`. Send `{"type":"ping"}` every 25 seconds, and `typing` or `delivered` with `conversation_id`. The server sends `{type, data}` for `message`, `typing`, `delivered`, `read` and `notification`.

## Example
```bash
curl -c jar -H 'Content-Type: application/json' -d '{"email":"admin@example.com","password":"YOUR_PASSWORD"}' http://localhost:8000/api/v1/auth/login
curl -b jar http://localhost:8000/api/v1/auth/me
```

## Endpoints

### POST `/api/v1/auth/login`
- Access: Public
- Request: `Login` (email, password)
- Response 200: `Me` (id, email, full_name, is_active, role_names, created_at, permission_names)

### GET `/api/v1/auth/me`
- Access: Signed in
- Response 200: `Me` (id, email, full_name, is_active, role_names, created_at, permission_names)

### POST `/api/v1/auth/refresh`
- Access: Public
- Response 204: no schema

### POST `/api/v1/auth/logout`
- Access: Signed in
- Response 204: no schema

### POST `/api/v1/auth/forgot-password`
- Access: Public
- Request: `Forgot` (email)
- Response 202: no schema

### POST `/api/v1/auth/reset-password`
- Access: Public
- Request: `Reset` (token, password)
- Response 204: no schema

### POST `/api/v1/auth/change-password`
- Access: Signed in
- Request: `ChangePassword` (current_password, new_password)
- Response 204: no schema

### GET `/api/v1/users`
- Access: users:manage
- Parameters: is_active, page, limit, search, sort_by, sort_order
- Response 200: `Page_UserOut_` (items, pagination)

### POST `/api/v1/users`
- Access: users:manage
- Request: `UserCreate` (email, full_name, role)
- Response 201: `UserOut` (id, email, full_name, is_active, role_names, created_at)

### PATCH `/api/v1/users/{user_id}/status`
- Access: users:manage
- Parameters: user_id
- Request: `UserStatus` (is_active)
- Response 200: `UserOut` (id, email, full_name, is_active, role_names, created_at)

### GET `/api/v1/audit-logs`
- Access: audit:read
- Parameters: page, limit, search, sort_by, sort_order
- Response 200: `Page_AuditOut_` (items, pagination)

### GET `/api/v1/departments`
- Access: Signed in
- Parameters: page, limit, search, sort_by, sort_order
- Response 200: `Page_DepartmentOut_` (items, pagination)

### POST `/api/v1/departments`
- Access: departments:write
- Request: `DepartmentIn` (name, parent_id, head_id)
- Response 201: `DepartmentOut` (id, name, is_active, parent_id, head_id)

### PATCH `/api/v1/departments/{item_id}`
- Access: departments:write
- Parameters: item_id
- Request: `DepartmentIn` (name, parent_id, head_id)
- Response 200: `DepartmentOut` (id, name, is_active, parent_id, head_id)

### DELETE `/api/v1/departments/{item_id}`
- Access: departments:write
- Parameters: item_id
- Response 204: no schema

### GET `/api/v1/designations`
- Access: Signed in
- Parameters: page, limit, search, sort_by, sort_order
- Response 200: `Page_DesignationOut_` (items, pagination)

### POST `/api/v1/designations`
- Access: departments:write
- Request: `NameIn` (name)
- Response 201: `DesignationOut` (id, name, is_active)

### PATCH `/api/v1/designations/{item_id}`
- Access: departments:write
- Parameters: item_id
- Request: `NameIn` (name)
- Response 200: `DesignationOut` (id, name, is_active)

### DELETE `/api/v1/designations/{item_id}`
- Access: departments:write
- Parameters: item_id
- Response 204: no schema

### GET `/api/v1/employees/export.csv`
- Access: employees:write
- Response 200: no schema

### POST `/api/v1/employees/import`
- Access: employees:write
- Request: `Body_import_csv_api_v1_employees_import_post` (file)
- Response 201: no schema

### GET `/api/v1/employees`
- Access: Signed in
- Parameters: department, designation, status, page, limit, search, sort_by, sort_order
- Response 200: `Page_EmployeeOut_` (items, pagination)

### GET `/api/v1/employees/me`
- Access: Signed in
- Response 200: `EmployeeDetail` (id, employee_code, full_name, email, department_id, designation_id, manager_id, employment_type, status, joining_date, work_location, phone, address, emergency_contact, date_of_birth, salary)

### PATCH `/api/v1/employees/me`
- Access: Signed in
- Request: `Contact-Input` (phone, address, emergency_contact)
- Response 200: `EmployeeDetail` (id, employee_code, full_name, email, department_id, designation_id, manager_id, employment_type, status, joining_date, work_location, phone, address, emergency_contact, date_of_birth, salary)

### GET `/api/v1/employees/{employee_id}`
- Access: Signed in
- Parameters: employee_id
- Response 200: `EmployeeDetail` (id, employee_code, full_name, email, department_id, designation_id, manager_id, employment_type, status, joining_date, work_location, phone, address, emergency_contact, date_of_birth, salary)

### POST `/api/v1/employees`
- Access: employees:write
- Request: `EmployeeCreate` (phone, address, emergency_contact, department_id, designation_id, manager_id, work_location, date_of_birth, salary, email, full_name, role, employee_code, employment_type, joining_date)
- Response 201: `EmployeeOut` (id, employee_code, full_name, email, department_id, designation_id, manager_id, employment_type, status, joining_date, work_location)

### PATCH `/api/v1/employees/{employee_id}`
- Access: employees:write
- Parameters: employee_id
- Request: `EmployeeUpdate` (phone, address, emergency_contact, department_id, designation_id, manager_id, work_location, date_of_birth, salary, employment_type, joining_date, status)
- Response 200: `EmployeeOut` (id, employee_code, full_name, email, department_id, designation_id, manager_id, employment_type, status, joining_date, work_location)

### DELETE `/api/v1/employees/{employee_id}`
- Access: employees:write
- Parameters: employee_id
- Response 204: no schema

### POST `/api/v1/attendance/check-in`
- Access: Signed in
- Response 201: `AttendanceOut` (id, employee_id, employee_name, work_date, check_in, check_out, is_late, left_early, worked_minutes)

### POST `/api/v1/attendance/check-out`
- Access: Signed in
- Response 200: `AttendanceOut` (id, employee_id, employee_name, work_date, check_in, check_out, is_late, left_early, worked_minutes)

### GET `/api/v1/attendance`
- Access: Signed in
- Parameters: employee_id, date_from, date_to, page, limit, search, sort_by, sort_order
- Response 200: `Page_AttendanceOut_` (items, pagination)

### PATCH `/api/v1/attendance/{record_id}`
- Access: attendance:manage
- Parameters: record_id
- Request: `Correction` (check_in, check_out, reason)
- Response 200: `AttendanceOut` (id, employee_id, employee_name, work_date, check_in, check_out, is_late, left_early, worked_minutes)

### GET `/api/v1/leaves/balances`
- Access: Signed in
- Response 200: list of `BalanceOut` (leave_type_id, name, allocated, remaining)

### POST `/api/v1/leaves`
- Access: leaves:apply
- Request: `LeaveIn` (leave_type_id, start_date, end_date, reason)
- Response 201: `LeaveOut` (id, employee_id, employee_name, leave_type_name, leave_type_id, start_date, end_date, days, reason, status)

### GET `/api/v1/leaves`
- Access: Signed in
- Parameters: status, page, limit, search, sort_by, sort_order
- Response 200: `Page_LeaveOut_` (items, pagination)

### POST `/api/v1/leaves/{leave_id}/cancel`
- Access: Signed in
- Parameters: leave_id
- Response 200: `LeaveOut` (id, employee_id, employee_name, leave_type_name, leave_type_id, start_date, end_date, days, reason, status)

### POST `/api/v1/leaves/{leave_id}/{decision}`
- Access: leaves:approve
- Parameters: leave_id, decision
- Response 200: `LeaveOut` (id, employee_id, employee_name, leave_type_name, leave_type_id, start_date, end_date, days, reason, status)

### GET `/api/v1/holidays`
- Access: Signed in
- Parameters: year
- Response 200: list of `HolidayOut` (id, day, name)

### POST `/api/v1/holidays`
- Access: attendance:manage
- Request: `HolidayIn` (name, day)
- Response 201: `HolidayOut` (id, day, name)

### GET `/api/v1/teams`
- Access: Signed in
- Parameters: page, limit, search, sort_by, sort_order
- Response 200: `Page_TeamOut_` (items, pagination)

### POST `/api/v1/teams`
- Access: teams:write
- Request: `TeamIn` (employee_ids, name, kind, lead_id)
- Response 201: `TeamOut` (id, name, kind, lead_id, member_ids)

### PUT `/api/v1/teams/{team_id}`
- Access: teams:write
- Parameters: team_id
- Request: `TeamIn` (employee_ids, name, kind, lead_id)
- Response 200: `TeamOut` (id, name, kind, lead_id, member_ids)

### GET `/api/v1/projects`
- Access: Signed in
- Parameters: status, page, limit, search, sort_by, sort_order
- Response 200: `Page_ProjectOut_` (items, pagination)

### POST `/api/v1/projects`
- Access: projects:write
- Request: `ProjectIn` (name, description, start_date, end_date, priority, budget, manager_id, team_id)
- Response 201: `ProjectOut` (id, name, description, start_date, end_date, status, priority, manager_id, team_id, member_ids, member_names)

### GET `/api/v1/projects/{project_id}`
- Access: Signed in
- Parameters: project_id
- Response 200: `ProjectDetail` (id, name, description, start_date, end_date, status, priority, manager_id, team_id, member_ids, member_names, budget, progress)

### PATCH `/api/v1/projects/{project_id}`
- Access: projects:write
- Parameters: project_id
- Request: `ProjectPatch` (nullable, name, description, start_date, end_date, status, priority, budget)
- Response 200: `ProjectOut` (id, name, description, start_date, end_date, status, priority, manager_id, team_id, member_ids, member_names)

### DELETE `/api/v1/projects/{project_id}`
- Access: projects:write
- Parameters: project_id
- Response 204: no schema

### POST `/api/v1/projects/{project_id}/members`
- Access: projects:write
- Parameters: project_id
- Request: `Members` (employee_ids)
- Response 200: `ProjectOut` (id, name, description, start_date, end_date, status, priority, manager_id, team_id, member_ids, member_names)

### DELETE `/api/v1/projects/{project_id}/members/{member_id}`
- Access: projects:write
- Parameters: project_id, member_id
- Response 204: no schema

### GET `/api/v1/projects/{project_id}/milestones`
- Access: Signed in
- Parameters: project_id
- Response 200: list of `MilestoneOut` (title, due_date, done, id)

### POST `/api/v1/projects/{project_id}/milestones`
- Access: projects:write
- Parameters: project_id
- Request: `MilestoneIn` (title, due_date, done)
- Response 201: `MilestoneOut` (title, due_date, done, id)

### GET `/api/v1/tasks`
- Access: Signed in
- Parameters: project_id, team_id, status, mine, overdue, page, limit, search, sort_by, sort_order
- Response 200: `Page_TaskOut_` (items, pagination)

### POST `/api/v1/tasks`
- Access: tasks:write
- Request: `TaskIn` (project_id, title, description, priority, due_date, dependency_ids)
- Response 201: `TaskOut` (id, project_id, title, description, status, priority, due_date, progress, assignee_ids, assignee_names, dependency_ids)

### PATCH `/api/v1/tasks/{task_id}`
- Access: Signed in
- Parameters: task_id
- Request: `TaskPatch` (nullable, title, description, priority, due_date, status, progress, dependency_ids)
- Response 200: `TaskOut` (id, project_id, title, description, status, priority, due_date, progress, assignee_ids, assignee_names, dependency_ids)

### POST `/api/v1/tasks/{task_id}/assign`
- Access: tasks:write
- Parameters: task_id
- Request: `Members` (employee_ids)
- Response 200: `TaskOut` (id, project_id, title, description, status, priority, due_date, progress, assignee_ids, assignee_names, dependency_ids)

### GET `/api/v1/tasks/{task_id}/comments`
- Access: Signed in
- Parameters: task_id, page, limit, search, sort_by, sort_order
- Response 200: `Page_CommentOut_` (items, pagination)

### POST `/api/v1/tasks/{task_id}/comments`
- Access: Signed in
- Parameters: task_id
- Request: `CommentIn` (body)
- Response 201: `CommentOut` (id, author_id, author_name, body, created_at)

### GET `/api/v1/tasks/{task_id}/activity`
- Access: Signed in
- Parameters: task_id, page, limit, search, sort_by, sort_order
- Response 200: `Page_AuditOut_` (items, pagination)

### GET `/api/v1/analytics/projects`
- Access: projects:write
- Response 200: no schema

### GET `/api/v1/analytics/hr`
- Access: employees:read
- Parameters: date_from, date_to, department
- Response 200: no schema

### GET `/api/v1/analytics/performance`
- Access: HR, Manager, SuperAdmin
- Parameters: cycle_id, department
- Response 200: no schema

### GET `/api/v1/conversations/contacts`
- Access: Signed in
- Parameters: page, limit, search, sort_by, sort_order
- Response 200: `Page_Contact_` (items, pagination)

### GET `/api/v1/conversations/presence`
- Access: Signed in
- Parameters: user_ids
- Response 200: no schema

### GET `/api/v1/conversations`
- Access: Signed in
- Parameters: page, limit, search, sort_by, sort_order
- Response 200: `Page_ConversationOut_` (items, pagination)

### POST `/api/v1/conversations`
- Access: Signed in
- Request: `ConversationIn` (user_ids, title, team_id)
- Response 200: `ConversationOut` (id, kind, title, members, updated_at, unread)

### GET `/api/v1/conversations/{conversation_id}/messages`
- Access: Signed in
- Parameters: conversation_id, before, limit
- Response 200: `MessageFeed` (items, next_cursor)

### POST `/api/v1/conversations/{conversation_id}/messages`
- Access: Signed in
- Parameters: conversation_id
- Request: `MessageIn` (client_id, body)
- Response 200: `MessageOut` (id, conversation_id, sender_id, client_id, body, created_at)

### POST `/api/v1/conversations/{conversation_id}/read`
- Access: Signed in
- Parameters: conversation_id
- Response 204: no schema

### GET `/api/v1/notifications`
- Access: Signed in
- Parameters: before, category, limit
- Response 200: `NotificationFeed` (items, next_cursor, unread)

### PATCH `/api/v1/notifications/{notification_id}/read`
- Access: Signed in
- Parameters: notification_id
- Response 204: no schema

### POST `/api/v1/notifications/read-all`
- Access: Signed in
- Response 204: no schema

### GET `/api/v1/notifications/preferences`
- Access: Signed in
- Response 200: list of `PreferenceIn` (category, in_app, email)

### PUT `/api/v1/notifications/preferences`
- Access: Signed in
- Request: `PreferenceIn` (category, in_app, email)
- Response 204: no schema

### GET `/api/v1/performance/cycles`
- Access: Signed in
- Parameters: page, limit, search, sort_by, sort_order
- Response 200: `Page_CycleOut_` (items, pagination)

### POST `/api/v1/performance/cycles`
- Access: employees:write
- Request: `CycleIn` (name, start_date, end_date, rating_max)
- Response 201: `CycleOut` (id, name, start_date, end_date, rating_max, is_open)

### POST `/api/v1/performance/cycles/{cycle_id}/enroll`
- Access: employees:write
- Parameters: cycle_id
- Response 200: no schema

### POST `/api/v1/performance/cycles/{cycle_id}/close`
- Access: employees:write
- Parameters: cycle_id
- Response 200: `CycleOut` (id, name, start_date, end_date, rating_max, is_open)

### GET `/api/v1/performance/reviews`
- Access: Signed in
- Parameters: cycle_id, employee_id, page, limit, search, sort_by, sort_order
- Response 200: `Page_ReviewOut_` (items, pagination)

### PUT `/api/v1/performance/reviews/{review_id}/{stage}`
- Access: Signed in
- Parameters: review_id, stage
- Request: `Assessment` (rating, comment)
- Response 200: `ReviewOut` (id, cycle_id, employee_id, employee_name, status, self_rating, self_comment, manager_rating, manager_comment)

### GET `/api/v1/performance/goals`
- Access: Signed in
- Parameters: cycle_id, employee_id, page, limit, search, sort_by, sort_order
- Response 200: `Page_GoalOut_` (items, pagination)

### POST `/api/v1/performance/goals`
- Access: Signed in
- Request: `GoalIn` (cycle_id, employee_id, title, unit, baseline, target)
- Response 201: `GoalOut` (id, cycle_id, employee_id, employee_name, title, unit, baseline, target, current, progress)

### POST `/api/v1/performance/goals/{goal_id}/progress`
- Access: Signed in
- Parameters: goal_id
- Request: `MetricIn` (value, note)
- Response 200: `GoalOut` (id, cycle_id, employee_id, employee_name, title, unit, baseline, target, current, progress)

### GET `/api/v1/performance/goals/{goal_id}/history`
- Access: Signed in
- Parameters: goal_id, page, limit, search, sort_by, sort_order
- Response 200: `Page_MetricOut_` (items, pagination)

### GET `/api/v1/reports/{name}.csv`
- Access: Signed in
- Parameters: name, date_from, date_to
- Response 200: no schema

### GET `/api/v1/documents`
- Access: Signed in
- Parameters: owner_type, owner_id, page, limit, search, sort_by, sort_order
- Response 200: `Page_DocumentOut_` (items, pagination)

### POST `/api/v1/documents`
- Access: Signed in
- Request: `Body_upload_api_v1_documents_post` (file, owner_type, owner_id, category)
- Response 201: `DocumentOut` (id, filename, category, size, uploaded_by, created_at)

### GET `/api/v1/documents/{document_id}/download`
- Access: Signed in
- Parameters: document_id
- Response 200: no schema

### DELETE `/api/v1/documents/{document_id}`
- Access: Signed in
- Parameters: document_id
- Response 204: no schema

### GET `/api/v1/announcements`
- Access: Signed in
- Parameters: page, limit, search, sort_by, sort_order
- Response 200: `Page_AnnouncementOut_` (items, pagination)

### POST `/api/v1/announcements`
- Access: Signed in
- Request: `AnnouncementIn` (title, body, scope, scope_id, important, publish_at, expires_at)
- Response 201: `AnnouncementOut` (id, title, body, scope, important, publish_at, expires_at, author_id)

### DELETE `/api/v1/announcements/{announcement_id}`
- Access: Signed in
- Parameters: announcement_id
- Response 204: no schema

### GET `/api/v1/calendar`
- Access: Signed in
- Parameters: month
- Response 200: no schema

### GET `/api/v1/dashboard`
- Access: Signed in
- Response 200: no schema

### GET `/health`
- Access: Public
- Response 200: no schema
