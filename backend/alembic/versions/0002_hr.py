from alembic import op

revision = "0002"
down_revision = "0001"


def upgrade():
    op.execute("""CREATE TABLE departments (
	name VARCHAR(100) NOT NULL, 
	parent_id UUID, 
	head_id UUID, 
	is_active BOOLEAN NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	id UUID NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (name), 
	FOREIGN KEY(parent_id) REFERENCES departments (id)
)""")
    op.execute("""CREATE TABLE designations (
	name VARCHAR(100) NOT NULL, 
	is_active BOOLEAN NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	id UUID NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (name)
)""")
    op.execute("""CREATE TABLE leave_types (
	name VARCHAR(50) NOT NULL, 
	annual_days INTEGER, 
	requires_hr BOOLEAN NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	id UUID NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (name)
)""")
    op.execute("""CREATE TABLE holidays (
	day DATE NOT NULL, 
	name VARCHAR(100) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	id UUID NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (day)
)""")
    op.execute("""CREATE TABLE employees (
	user_id UUID NOT NULL, 
	employee_code VARCHAR(30) NOT NULL, 
	department_id UUID, 
	designation_id UUID, 
	manager_id UUID, 
	employment_type VARCHAR(20) NOT NULL, 
	status VARCHAR(20) NOT NULL, 
	joining_date DATE NOT NULL, 
	work_location VARCHAR(100), 
	phone VARCHAR(30), 
	date_of_birth DATE, 
	address VARCHAR(500), 
	emergency_contact VARCHAR(200), 
	salary NUMERIC(12, 2), 
	deleted_at TIMESTAMP WITH TIME ZONE, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	id UUID NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (user_id), 
	FOREIGN KEY(user_id) REFERENCES users (id), 
	UNIQUE (employee_code), 
	FOREIGN KEY(department_id) REFERENCES departments (id), 
	FOREIGN KEY(designation_id) REFERENCES designations (id), 
	FOREIGN KEY(manager_id) REFERENCES employees (id)
)""")
    op.execute("""CREATE INDEX ix_employees_status ON employees (status)""")
    op.execute("""CREATE INDEX ix_employees_department_id ON employees (department_id)""")
    op.execute("""CREATE INDEX ix_employees_designation_id ON employees (designation_id)""")
    op.execute("""CREATE INDEX ix_employees_manager_id ON employees (manager_id)""")
    op.execute("""CREATE TABLE attendance_records (
	employee_id UUID NOT NULL, 
	work_date DATE NOT NULL, 
	check_in TIMESTAMP WITH TIME ZONE NOT NULL, 
	check_out TIMESTAMP WITH TIME ZONE, 
	is_late BOOLEAN NOT NULL, 
	left_early BOOLEAN NOT NULL, 
	worked_minutes INTEGER NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	id UUID NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (employee_id, work_date), 
	FOREIGN KEY(employee_id) REFERENCES employees (id)
)""")
    op.execute("""CREATE INDEX ix_attendance_records_work_date ON attendance_records (work_date)""")
    op.execute("""CREATE TABLE leave_requests (
	employee_id UUID NOT NULL, 
	leave_type_id UUID NOT NULL, 
	start_date DATE NOT NULL, 
	end_date DATE NOT NULL, 
	days INTEGER NOT NULL, 
	reason VARCHAR(500) NOT NULL, 
	status VARCHAR(20) NOT NULL, 
	decided_by UUID, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	id UUID NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(employee_id) REFERENCES employees (id), 
	FOREIGN KEY(leave_type_id) REFERENCES leave_types (id), 
	FOREIGN KEY(decided_by) REFERENCES users (id)
)""")
    op.execute("""CREATE INDEX ix_leave_requests_status ON leave_requests (status)""")
    op.execute("""CREATE INDEX ix_leave_requests_employee_id ON leave_requests (employee_id)""")
    op.execute("""ALTER TABLE departments ADD CONSTRAINT fk_department_head FOREIGN KEY(head_id) REFERENCES employees (id)""")
    op.execute("""INSERT INTO leave_types (id, name, annual_days, requires_hr) VALUES
(gen_random_uuid(), 'Annual', 18, false), (gen_random_uuid(), 'Sick', 10, false),
(gen_random_uuid(), 'Casual', 7, false), (gen_random_uuid(), 'Unpaid', NULL, true)""")


def downgrade():
    op.execute("DROP TABLE departments, designations, employees, attendance_records, leave_types, holidays, leave_requests CASCADE")
