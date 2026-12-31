from alembic import op

revision = "0006"
down_revision = "0005"


def upgrade():
    op.execute("""CREATE TABLE documents (
	owner_type VARCHAR(20) NOT NULL, 
	owner_id UUID NOT NULL, 
	category VARCHAR(30) NOT NULL, 
	filename VARCHAR(200) NOT NULL, 
	content_type VARCHAR(100) NOT NULL, 
	size INTEGER NOT NULL, 
	storage_key VARCHAR(64) NOT NULL, 
	uploaded_by UUID NOT NULL, 
	deleted_at TIMESTAMP WITH TIME ZONE, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	id UUID NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (storage_key), 
	FOREIGN KEY(uploaded_by) REFERENCES users (id)
)""")
    op.execute("""CREATE INDEX ix_documents_owner ON documents (owner_type, owner_id)""")


def downgrade():
    op.execute("DROP TABLE documents CASCADE")
