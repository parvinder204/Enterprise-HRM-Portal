from alembic import op

revision = "0007"
down_revision = "0006"


def upgrade():
    op.execute("""CREATE TABLE announcements (
	title VARCHAR(150) NOT NULL, 
	body VARCHAR(4000) NOT NULL, 
	scope VARCHAR(12) NOT NULL, 
	scope_id UUID, 
	important BOOLEAN NOT NULL, 
	publish_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	expires_at TIMESTAMP WITH TIME ZONE, 
	author_id UUID NOT NULL, 
	notified_at TIMESTAMP WITH TIME ZONE, 
	deleted_at TIMESTAMP WITH TIME ZONE, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	id UUID NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(author_id) REFERENCES users (id)
)""")
    op.execute("""CREATE INDEX ix_announcements_publish_at ON announcements (publish_at)""")


def downgrade():
    op.execute("DROP TABLE announcements CASCADE")
