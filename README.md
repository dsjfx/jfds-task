# jfds-task

jfds-task is a personal task management backend service built with FastAPI. It helps users organize daily plans, create and update tasks, and view task schedules by date or date range, making it suitable for Gantt-style planning and workflow tracking.

## Main functions

- User authentication: register, log in, and retrieve the current user information using JWT.
- Task management: create, update, delete, mark tasks as completed, and revert task status.
- Task querying: retrieve tasks for a specific day or for a date range such as one week of data.
- API integration: return structured JSON responses that can be consumed easily by a frontend or dashboard.

## Tech stack

- FastAPI
- MySQL
- JWT authentication
- Python 3.10+

## Quick start

1. Install dependencies: `poetry install`
2. Configure the database settings in `config.py`
3. Start the service: `poetry run python -m jfds_task.main`
4. Open the API docs at `http://localhost:8000/docs`
