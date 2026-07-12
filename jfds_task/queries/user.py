# SQL query definitions for user operations.
# 
# Each constant below is a parameterized SQL statement used by the
# database helpers. Placeholders (`%s`) indicate parameters supplied at
# execution time. Times and dates are formatted in the query for a
# consistent API response shape.


# -----------------------------------------------------------------------------
# Retrieve a single user by their `username`. Returns all user fields with formatted
# time and date strings.
GET_USER_BY_USERNAME = """
    SELECT 
        id, username, password, nickname, email, avatar, role
    FROM ds_user
    WHERE username = %s and status = 1
"""

# -----------------------------------------------------------------------------
# Retrieve a single user by their `id`. Returns all user fields with formatted
# time and date strings.
GET_USER_BY_ID = """
    SELECT 
        id, username, nickname, email, avatar, role
    FROM ds_user
    WHERE id = %s and status = 1
"""

# -----------------------------------------------------------------------------
# Insert a new user into `ds_user` with `username`, `password`, and optional
# fields like `nickname`, `email`, and `avatar`.
CREATE_USER = """
    INSERT INTO ds_user (username, password, nickname, email)
    VALUES (%s, %s, %s, %s)
"""

# -----------------------------------------------------------------------------
# Update an existing user's last login timestamp and IP address. The `id` identifies 
# the row to update.
UPDATE_USER_LOGIN = """
    UPDATE ds_user
    SET last_login_at = NOW(), last_login_ip = %s
    WHERE id = %s
"""

# -----------------------------------------------------------------------------
# Update an existing user's profile information. Uses `COALESCE` to leave fields 
# unchanged when `NULL` values are supplied; `id` identifies the row to update.
UPDATE_USER_INFO = """
    UPDATE ds_user
    SET 
        nickname = COALESCE(%s, nickname),
        email = COALESCE(%s, email),
        avatar = COALESCE(%s, avatar)
    WHERE id = %s
"""

# -----------------------------------------------------------------------------
# Update an existing user's password. The `id` identifies the row to update.
UPDATE_USER_PASSWORD = """
    UPDATE ds_user
    SET password = %s
    WHERE id = %s
"""

# -----------------------------------------------------------------------------
# Soft delete a user by setting their `status` to 0. The `id` identifies the row 
# to update. This allows for user deactivation without removing their data.
DELETE_USER = """
    UPDATE ds_user
    SET status = 0
    WHERE id = %s
"""