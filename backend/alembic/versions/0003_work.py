from alembic import op

revision = "0003"
down_revision = "0002"


def upgrade():
    op.execute("""CREATE TABLE teams (
	name VARCHAR(100) NOT NULL, 
	kind VARCHAR(10) NOT NULL, 
	owner_id UUID, 
	lead_id UUID, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	id UUID NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (name), 
	FOREIGN KEY(owner_id) REFERENCES employees (id), 
	FOREIGN KEY(lead_id) REFERENCES employees (id)
)""")
    op.execute("""CREATE INDEX ix_teams_owner_id ON teams (owner_id)""")
    op.execute("""CREATE TABLE projects (
	name VARCHAR(150) NOT NULL, 
	description VARCHAR(2000) NOT NULL, 
	start_date DATE NOT NULL, 
	end_date DATE NOT NULL, 
	status VARCHAR(20) NOT NULL, 
	priority VARCHAR(10) NOT NULL, 
	budget NUMERIC(14, 2), 
	manager_id UUID NOT NULL, 
	team_id UUID, 
	archived_at TIMESTAMP WITH TIME ZONE, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	id UUID NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(manager_id) REFERENCES employees (id), 
	FOREIGN KEY(team_id) REFERENCES teams (id)
)""")
    op.execute("""CREATE INDEX ix_projects_manager_id ON projects (manager_id)""")
    op.execute("""CREATE INDEX ix_projects_status ON projects (status)""")
    op.execute("""CREATE TABLE team_members (
	team_id UUID NOT NULL, 
	employee_id UUID NOT NULL, 
	PRIMARY KEY (team_id, employee_id), 
	FOREIGN KEY(team_id) REFERENCES teams (id) ON DELETE CASCADE, 
	FOREIGN KEY(employee_id) REFERENCES employees (id) ON DELETE CASCADE
)""")
    op.execute("""CREATE TABLE project_milestones (
	project_id UUID NOT NULL, 
	title VARCHAR(150) NOT NULL, 
	due_date DATE NOT NULL, 
	done BOOLEAN NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	id UUID NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(project_id) REFERENCES projects (id) ON DELETE CASCADE
)""")
    op.execute("""CREATE INDEX ix_project_milestones_project_id ON project_milestones (project_id)""")
    op.execute("""CREATE TABLE tasks (
	project_id UUID NOT NULL, 
	title VARCHAR(150) NOT NULL, 
	description VARCHAR(2000) NOT NULL, 
	status VARCHAR(20) NOT NULL, 
	priority VARCHAR(10) NOT NULL, 
	due_date DATE, 
	progress INTEGER NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	id UUID NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(project_id) REFERENCES projects (id) ON DELETE CASCADE
)""")
    op.execute("""CREATE INDEX ix_tasks_status ON tasks (status)""")
    op.execute("""CREATE INDEX ix_tasks_project_id ON tasks (project_id)""")
    op.execute("""CREATE INDEX ix_tasks_due_date ON tasks (due_date)""")
    op.execute("""CREATE TABLE project_members (
	project_id UUID NOT NULL, 
	employee_id UUID NOT NULL, 
	PRIMARY KEY (project_id, employee_id), 
	FOREIGN KEY(project_id) REFERENCES projects (id) ON DELETE CASCADE, 
	FOREIGN KEY(employee_id) REFERENCES employees (id) ON DELETE CASCADE
)""")
    op.execute("""CREATE TABLE task_comments (
	task_id UUID NOT NULL, 
	author_id UUID NOT NULL, 
	body VARCHAR(2000) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	id UUID NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(task_id) REFERENCES tasks (id) ON DELETE CASCADE, 
	FOREIGN KEY(author_id) REFERENCES users (id)
)""")
    op.execute("""CREATE INDEX ix_task_comments_task_id ON task_comments (task_id)""")
    op.execute("""CREATE TABLE task_assignees (
	task_id UUID NOT NULL, 
	employee_id UUID NOT NULL, 
	PRIMARY KEY (task_id, employee_id), 
	FOREIGN KEY(task_id) REFERENCES tasks (id) ON DELETE CASCADE, 
	FOREIGN KEY(employee_id) REFERENCES employees (id) ON DELETE CASCADE
)""")
    op.execute("""CREATE TABLE task_dependencies (
	task_id UUID NOT NULL, 
	depends_on_id UUID NOT NULL, 
	PRIMARY KEY (task_id, depends_on_id), 
	FOREIGN KEY(task_id) REFERENCES tasks (id) ON DELETE CASCADE, 
	FOREIGN KEY(depends_on_id) REFERENCES tasks (id) ON DELETE CASCADE
)""")


def downgrade():
    op.execute("DROP TABLE teams, projects, project_milestones, tasks, task_comments, team_members, project_members, task_assignees, task_dependencies CASCADE")
