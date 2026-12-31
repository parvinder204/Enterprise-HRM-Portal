from alembic import op

revision = "0005"
down_revision = "0004"


def upgrade():
    op.execute("""CREATE TABLE performance_cycles (
	name VARCHAR(100) NOT NULL, 
	start_date DATE NOT NULL, 
	end_date DATE NOT NULL, 
	rating_max INTEGER NOT NULL, 
	is_open BOOLEAN NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	id UUID NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (name)
)""")
    op.execute("""CREATE TABLE performance_reviews (
	cycle_id UUID NOT NULL, 
	employee_id UUID NOT NULL, 
	status VARCHAR(20) NOT NULL, 
	self_rating INTEGER, 
	self_comment VARCHAR(3000), 
	manager_rating INTEGER, 
	manager_comment VARCHAR(3000), 
	reviewer_id UUID, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	id UUID NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (cycle_id, employee_id), 
	FOREIGN KEY(cycle_id) REFERENCES performance_cycles (id), 
	FOREIGN KEY(employee_id) REFERENCES employees (id), 
	FOREIGN KEY(reviewer_id) REFERENCES users (id)
)""")
    op.execute("""CREATE INDEX ix_performance_reviews_employee_id ON performance_reviews (employee_id)""")
    op.execute("""CREATE TABLE performance_goals (
	cycle_id UUID NOT NULL, 
	employee_id UUID NOT NULL, 
	title VARCHAR(150) NOT NULL, 
	unit VARCHAR(30) NOT NULL, 
	baseline NUMERIC(14, 2) NOT NULL, 
	target NUMERIC(14, 2) NOT NULL, 
	current NUMERIC(14, 2) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	id UUID NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(cycle_id) REFERENCES performance_cycles (id), 
	FOREIGN KEY(employee_id) REFERENCES employees (id)
)""")
    op.execute("""CREATE INDEX ix_performance_goals_employee_id ON performance_goals (employee_id)""")
    op.execute("""CREATE INDEX ix_performance_goals_cycle_id ON performance_goals (cycle_id)""")
    op.execute("""CREATE TABLE performance_metrics (
	goal_id UUID NOT NULL, 
	author_id UUID NOT NULL, 
	value NUMERIC(14, 2) NOT NULL, 
	note VARCHAR(500) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	id UUID NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(goal_id) REFERENCES performance_goals (id) ON DELETE CASCADE, 
	FOREIGN KEY(author_id) REFERENCES users (id)
)""")
    op.execute("""CREATE INDEX ix_performance_metrics_goal_id ON performance_metrics (goal_id)""")


def downgrade():
    op.execute("DROP TABLE performance_cycles, performance_reviews, performance_goals, performance_metrics CASCADE")
