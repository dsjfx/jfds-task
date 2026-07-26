# SQL query definitions for task operations.
#
# Each constant below is a parameterized SQL statement used by the
# database helpers. Placeholders (`%s`) indicate parameters supplied at
# execution time. Times and dates are formatted in the query for a
# consistent API response shape.


# -----------------------------------------------------------------------------
# GET_TASKS_BY_DATE
# Retrieve tasks scheduled for a specific date (`plan_date`). Results are ordered
# by `is_done` (incomplete first) then `start_time`.
GET_TASKS_BY_DATE = """
    SELECT 
        id, 
        name,
        description,
        status,
        plan_date,
        TIME_FORMAT(start_time, '%%H:%%i') AS start_time,
        TIME_FORMAT(end_time, '%%H:%%i') AS end_time,
        is_done,
        remark,
        user_id,
        DATE_FORMAT(created_at, '%%Y-%%m-%%d %%H:%%i:%%s') AS created_at,
        DATE_FORMAT(updated_at, '%%Y-%%m-%%d %%H:%%i:%%s') AS updated_at
    FROM ds_tasks
    WHERE (status = 1 or status = 2) and plan_date = %s and user_id = %s
    ORDER BY is_done ASC, start_time ASC
"""

# -----------------------------------------------------------------------------
# GET_TASKS_BY_DATE_RANGE
# Retrieve tasks scheduled between a start date and an end date (inclusive).
GET_TASKS_BY_DATE_RANGE = """
    SELECT 
        id, 
        name,
        description,
        status,
        plan_date,
        TIME_FORMAT(start_time, '%%H:%%i') AS start_time,
        TIME_FORMAT(end_time, '%%H:%%i') AS end_time,
        is_done,
        remark,
        user_id,
        DATE_FORMAT(created_at, '%%Y-%%m-%%d %%H:%%i:%%s') AS created_at,
        DATE_FORMAT(updated_at, '%%Y-%%m-%%d %%H:%%i:%%s') AS updated_at
    FROM ds_tasks
    WHERE (status = 1 or status = 2)
      AND plan_date BETWEEN %s AND %s
      AND user_id = %s
    ORDER BY plan_date ASC, is_done ASC, start_time ASC
"""

# -----------------------------------------------------------------------------
# GET_TASK_BY_ID
# Retrieve a single task by its `id`. Returns all task fields with formatted
# time and date strings.
GET_TASK_BY_ID = """
    SELECT 
        id, 
        name,
        description,
        status,
        plan_date,
        TIME_FORMAT(start_time, '%%H:%%i') AS start_time,
        TIME_FORMAT(end_time, '%%H:%%i') AS end_time,
        is_done,
        remark,
        user_id,
        DATE_FORMAT(created_at, '%%Y-%%m-%%d %%H:%%i:%%s') AS created_at,
        DATE_FORMAT(updated_at, '%%Y-%%m-%%d %%H:%%i:%%s') AS updated_at
    FROM ds_tasks
    WHERE id = %s
    AND (status = 1 or status = 2)
"""

# -----------------------------------------------------------------------------
# CREATE_TASK
# Insert a new task into `ds_tasks` with `name`, `status`, `plan_date`,
# `start_time`, and `end_time`.
CREATE_TASK = """
    INSERT INTO ds_tasks (name, plan_date, start_time, end_time, user_id, description)
    VALUES (%s, %s, %s, %s, %s, %s)
"""

# -----------------------------------------------------------------------------
# UPDATE_TASK_REMARK
# Update only the description field for a task.
UPDATE_TASK_REMARK = """
    UPDATE ds_tasks
    SET remark = %s
    WHERE id = %s
    AND (status = 1 or status = 2)
    AND user_id = %s
"""

# -----------------------------------------------------------------------------
# UPDATE_TASK
# Update an existing task. Uses `COALESCE` to leave fields unchanged when `NULL`
# values are supplied; `id` identifies the row to update.
UPDATE_TASK = """
    UPDATE ds_tasks
    SET 
        name = COALESCE(%s, name),
        description = COALESCE(%s, description),
        plan_date = COALESCE(%s, plan_date),
        start_time = COALESCE(%s, start_time),
        end_time = COALESCE(%s, end_time),
        user_id = COALESCE(%s, user_id)
    WHERE id = %s
    AND (status = 1 or status = 2)
    AND user_id = %s
"""

# -----------------------------------------------------------------------------
# TOGGLE_TASK_DONE
# Toggle task completion: set `is_done` to the provided boolean for the given `id`.
TOGGLE_TASK_DONE = """
    UPDATE ds_tasks
    SET is_done = %s
    WHERE id = %s
    AND (status = 1 or status = 2)
    AND user_id = %s
"""

# -----------------------------------------------------------------------------
# DELETE_TASK
# Delete a single task identified by `id`.
DELETE_TASK = """
    UPDATE ds_tasks
    SET status = 0
    WHERE id = %s
    AND user_id = %s
    AND (status = 1 or status = 2)
"""

# -----------------------------------------------------------------------------
# DELETE_DONE_TASKS
# Bulk delete tasks that are marked done for a specific `plan_date`.
DELETE_DONE_TASKS = """
    UPDATE ds_tasks
    SET status = 0
    WHERE plan_date = %s
    AND user_id = %s
    AND (status = 1 or status = 2)
"""

# -----------------------------------------------------------------------------
# BACKOUT_TASK
# Backout a single task identified by `id`.
BACKOUT_TASK = """
    UPDATE ds_tasks
    SET status = %s
    WHERE id = %s
    AND user_id = %s
    AND status = %s
"""