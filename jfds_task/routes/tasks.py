import logging

from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List
from datetime import date
from jfds_task.auth import get_current_user
from jfds_task.database import execute_query, execute_insert
from jfds_task.queries.task import *
from jfds_task.models import (
    ApiResponse, success, error, TaskCreate, TaskUpdate, TaskToggleDone, 
    TaskRemarkUpdate, TaskResponse, TaskBackoutOpt
)


router = APIRouter(prefix="/tasks", tags=["Task Management"])


@router.get("/", response_model=ApiResponse[List[TaskResponse]])
async def get_tasks_by_date(
    plan_date: date = Query(..., description="plan date, YYYY-MM-DD"),
    # user_id: int = Query(..., description="user id"),
    current_user: dict = Depends(get_current_user)
):
    """Retrieve all tasks scheduled for a specific date.

    This endpoint returns a list of task records for the provided plan_date.
    If no tasks exist for that date, it returns an empty list.
    """
    logger = logging.getLogger(__name__)
    try:
        rows = await execute_query(GET_TASKS_BY_DATE, (plan_date, current_user['id']))
        logger.info("Rows type:", type(rows))
        if rows and isinstance(rows, (list, tuple)):
            logger.info("First row type:", type(rows[0]))
            logger.info("First row content:", rows[0])
            logger.info("First row keys (if dict):", rows[0].keys() if isinstance(rows[0], dict) else "Not a dict")
            tasks = [TaskResponse(**row) for row in rows]
            return success(
                data=tasks,
                msg=f"Retrieved {plan_date} task successfully"
            )
        else:
            return success(data=[], msg=f"Retrieved {plan_date} task successfully")
    except Exception as e:
        return error(
            msg=f"Failed to retrieve tasks for {plan_date}: {str(e)}",
            code=500
        )


@router.get("/range", response_model=ApiResponse[List[TaskResponse]])
async def get_tasks_by_date_range(
    start_date: date = Query(..., description="start date, YYYY-MM-DD"),
    end_date: date = Query(..., description="end date, YYYY-MM-DD"),
    current_user: dict = Depends(get_current_user)
):
    """Retrieve all tasks scheduled between a start date and an end date.

    This endpoint supports range queries such as a one-week view by passing
    a start_date and end_date pair.
    """
    if end_date < start_date:
        return error(msg="end_date must be on or after start_date", code=400)

    logger = logging.getLogger(__name__)
    try:
        rows = await execute_query(
            GET_TASKS_BY_DATE_RANGE,
            (start_date, end_date, current_user['id'])
        )
        tasks = [TaskResponse(**row) for row in rows] if rows else []
        return success(
            data=tasks,
            msg=f"Retrieved tasks from {start_date} to {end_date} successfully"
        )
    except Exception as e:
        return error(
            msg=f"Failed to retrieve tasks from {start_date} to {end_date}: {str(e)}",
            code=500
        )


@router.post("/", response_model=ApiResponse[TaskResponse], status_code=201)
async def create_task(
    task: TaskCreate,
    current_user: dict = Depends(get_current_user)
    ):
    """Create a new task and return the created task details.

    The API inserts a new task with name, plan date, start time, end time, and user_id.
    If insertion succeeds, it fetches and returns the created task record.
    """
    user_id = current_user['id']
    task_id = await execute_insert(
        CREATE_TASK,
        (task.name, task.plan_date, task.start_time, task.end_time, user_id, task.description)
    )
    
    if not task_id:
        raise HTTPException(status_code=500, detail="creation failed")
    
    row = await execute_query(GET_TASK_BY_ID, (task_id,), fetch_one=True)
    if not row:
        raise HTTPException(status_code=404, detail="task created but query failed")
    
    return success(data=row, msg="Task created successfully")


@router.patch("/{task_id}/remark", response_model=ApiResponse[TaskResponse])
async def update_task_remark(
    task_id: int, 
    payload: TaskRemarkUpdate,
    current_user: dict = Depends(get_current_user)
    ):
    """Update only the description for a task by ID."""
    user_id = current_user['id']
    existing = await execute_query(GET_TASK_BY_ID, (task_id,), fetch_one=True)
    if not existing:
        raise HTTPException(status_code=404, detail="task not found")

    rows_affected = await execute_query(
        UPDATE_TASK_REMARK,
        (payload.remark, task_id, user_id)
    )

    if rows_affected == 0:
        raise HTTPException(status_code=500, detail="update failed")

    row = await execute_query(GET_TASK_BY_ID, (task_id,), fetch_one=True)
    return success(data=row, msg="Task description updated successfully")


@router.put("/{task_id}", response_model=ApiResponse[TaskResponse])
async def update_task(
    task_id: int, 
    task: TaskUpdate,
    current_user: dict = Depends(get_current_user)
    ):
    """Update an existing task by its ID and return the updated task.

    This endpoint verifies the task exists, applies the provided updates,
    and then returns the refreshed task record.
    """
    logger = logging.getLogger(__name__)

    user_id = current_user['id']
    existing = await execute_query(GET_TASK_BY_ID, (task_id,), fetch_one=True)
    if not existing:
        raise HTTPException(status_code=404, detail="task not found")

    # logger.info(f"Executing SQL: {UPDATE_TASK}")
    # logger.info(f"With params: {task.name}, {task.plan_date}, {task.start_time},{task.end_time},{user_id}, {task_id}")
    rows_affected = await execute_query(
        UPDATE_TASK,
        (
            task.name,
            task.description,
            task.plan_date,
            task.start_time,
            task.end_time,
            task.user_id,
            task_id,
            user_id
        )
    )
    
    if rows_affected == 0:
        logger.error(
            f"Update failed for task_id={task_id}: no rows affected",
            exc_info=True
        )
        raise HTTPException(status_code=500, detail="update failed")
    
    row = await execute_query(GET_TASK_BY_ID, (task_id,), fetch_one=True)
    return success(data=row, msg="Task updated successfully")


@router.patch("/{task_id}/toggle-done", response_model=ApiResponse[TaskResponse])
async def toggle_task_done(
    task_id: int, 
    data: TaskToggleDone,
    current_user: dict = Depends(get_current_user)
    ):
    """Set the completion status of a task and return the updated record.

    This endpoint updates the is_done flag for the specified task ID.
    It returns the task after the completion state has been changed.
    """
    user_id = current_user['id']
    existing = await execute_query(GET_TASK_BY_ID, (task_id,), fetch_one=True)
    if not existing:
        raise HTTPException(status_code=404, detail="task not found")
    
    rows_affected = await execute_query(
        TOGGLE_TASK_DONE,
        (data.is_done, task_id, user_id)
    )
    
    if rows_affected == 0:
        raise HTTPException(status_code=500, detail="update failed")
    
    row = await execute_query(GET_TASK_BY_ID, (task_id,), fetch_one=True)
    return success(data=row, msg="Task completion status updated successfully")


@router.delete("/{task_id}")
async def delete_task(
    task_id: int,
    current_user: dict = Depends(get_current_user)
    ):
    """Update status of a single task identified by its ID.

    Returns HTTP 204 No Content when the task is deleted.
    If the task does not exist, it returns a 404 error.
    """
    rows_affected = await execute_query(DELETE_TASK, (task_id, current_user["id"]))
    if rows_affected == 0:
        raise HTTPException(status_code=404, detail="task not found")
    return success(msg="Task deleted successfully")


@router.delete("/")
async def clear_done_tasks(
    plan_date: date = Query(..., description="need to delete all completed tasks for this date, YYYY-MM-DD"),
    # user_id: int = Query(..., description="user id")
    current_user: dict = Depends(get_current_user)
):
    """Delete all completed tasks for a specific date.

    This endpoint removes every task that is marked done for the given plan_date.
    It returns HTTP 204 even if no completed tasks were found.
    """
    await execute_query(DELETE_DONE_TASKS, (plan_date, current_user["id"]))
    return success(msg=f"All completed tasks for {plan_date} have been deleted successfully")


@router.post("/backout/{task_id}")
async def backout_task(
    task_id: int,
    data: TaskBackoutOpt,
    current_user: dict = Depends(get_current_user)
    ):
    """Update status of a single task identified by its ID.

    Returns HTTP 204 No Content when the task is deleted.
    If the task does not exist, it returns a 404 error.
    """
    user_id = current_user['id']
    existing = await execute_query(GET_TASK_BY_ID, (task_id,), fetch_one=True)
    if not existing:
        raise HTTPException(status_code=404, detail="task not found")
        
    rows_affected = await execute_query(BACKOUT_TASK, (data.new_status, task_id, user_id, data.old_status))
    if rows_affected == 0:
        raise HTTPException(status_code=500, detail="backout failed")

    row = await execute_query(GET_TASK_BY_ID, (task_id,), fetch_one=True)
    
    return success(data=row, msg="Task backout successfully")
