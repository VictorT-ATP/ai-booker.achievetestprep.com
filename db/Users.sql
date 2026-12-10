-- users definition

-- Drop table

-- DROP TABLE users;

CREATE TABLE users (
	id INT AUTO_INCREMENT PRIMARY KEY,
	email VARCHAR(255) NOT NULL,
	full_name VARCHAR(255) NULL,
	google_sub VARCHAR(255) NULL,
	is_active BOOLEAN DEFAULT true NOT NULL,
	created_at DATETIME DEFAULT now() NOT NULL,
	last_seen_at DATETIME NULL,
	CONSTRAINT users_email_key UNIQUE (email),
	CONSTRAINT users_google_sub_key UNIQUE (google_sub)
);


-- user_roles definition

-- Drop table

-- DROP TABLE user_roles;

CREATE TABLE user_roles (
	user_id INT,
	role ENUM('auditor', 'user', 'admin') NOT NULL DEFAULT 'auditor',
	granted_at DATETIME DEFAULT now() NOT NULL,
	CONSTRAINT user_roles_pkey UNIQUE KEY (user_id, role),
	CONSTRAINT user_roles_user_id_fkey FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);
