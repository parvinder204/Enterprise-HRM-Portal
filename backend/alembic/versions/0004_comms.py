from alembic import op

revision = "0004"
down_revision = "0003"


def upgrade():
    op.execute("""CREATE TABLE conversations (
	kind VARCHAR(10) NOT NULL, 
	title VARCHAR(100), 
	direct_key VARCHAR(80), 
	team_id UUID, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	id UUID NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (direct_key), 
	UNIQUE (team_id), 
	FOREIGN KEY(team_id) REFERENCES teams (id)
)""")
    op.execute("""CREATE TABLE notifications (
	user_id UUID NOT NULL, 
	category VARCHAR(20) NOT NULL, 
	title VARCHAR(150) NOT NULL, 
	body VARCHAR(500) NOT NULL, 
	read_at TIMESTAMP WITH TIME ZONE, 
	dedupe_key VARCHAR(150), 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	id UUID NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE, 
	UNIQUE (dedupe_key)
)""")
    op.execute("""CREATE INDEX ix_notifications_feed ON notifications (user_id, created_at, id)""")
    op.execute("""CREATE TABLE notification_preferences (
	user_id UUID NOT NULL, 
	category VARCHAR(20) NOT NULL, 
	in_app BOOLEAN NOT NULL, 
	email BOOLEAN NOT NULL, 
	PRIMARY KEY (user_id, category), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
)""")
    op.execute("""CREATE TABLE conversation_members (
	conversation_id UUID NOT NULL, 
	user_id UUID NOT NULL, 
	last_read_at TIMESTAMP WITH TIME ZONE, 
	last_delivered_at TIMESTAMP WITH TIME ZONE, 
	PRIMARY KEY (conversation_id, user_id), 
	FOREIGN KEY(conversation_id) REFERENCES conversations (id) ON DELETE CASCADE, 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
)""")
    op.execute("""CREATE INDEX ix_conversation_members_user_id ON conversation_members (user_id)""")
    op.execute("""CREATE TABLE messages (
	conversation_id UUID NOT NULL, 
	sender_id UUID NOT NULL, 
	client_id UUID NOT NULL, 
	body VARCHAR(4000) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	id UUID NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (sender_id, client_id), 
	FOREIGN KEY(conversation_id) REFERENCES conversations (id) ON DELETE CASCADE, 
	FOREIGN KEY(sender_id) REFERENCES users (id) ON DELETE CASCADE
)""")
    op.execute("""CREATE INDEX ix_messages_history ON messages (conversation_id, created_at, id)""")


def downgrade():
    op.execute("DROP TABLE conversations, conversation_members, messages, notifications, notification_preferences CASCADE")
