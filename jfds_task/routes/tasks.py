from fastapi import APIRouter, HTTPException, Query
from typing import List, Optional
from datetime import date, time
from jfds_task.models import TaskCreate, TaskUpdate, TaskToggleDone, TaskResponse
from jfds_task.database import execute_query, execute_insert
from jfds_task.queries import *
from jfds_task.response import success, error, ApiResponse

router = APIRouter(prefix="/tasks", tags=["Task Management"])

@router.get("/", response_model=ApiResponse[List[TaskResponse]])
async def get_tasks_by_date(
    plan_date: date = Query(..., description="plan date, YYYY-MM-DD")
):
    """Retrieve all tasks scheduled for a specific date.

    This endpoint returns a list of task records for the provided plan_date.
    If no tasks exist for that date, it returns an empty list.
    """
    try:
        rows = await execute_query(GET_TASKS_BY_DATE, (plan_date,))
        return success(
            data=rows if rows else [],
            msg=f"Retrieved {plan_date} task successfully"
        )
    except Exception as e:
        return error(
            msg=f"Failed to retrieve tasks for {plan_date}: {str(e)}",
            code=500
        )

@router.post("/", response_model=ApiResponse[TaskResponse], status_code=201)
async def create_task(task: TaskCreate):
    """Create a new task and return the created task details.

    The API inserts a new task with name, plan date, start time, and end time.
    If insertion succeeds, it fetches and returns the created task record.
    """
    task_id = await execute_insert(
        CREATE_TASK,
        (task.name, task.plan_date, task.start_time, task.end_time)
    )
    
    if not task_id:
        raise HTTPException(status_code=500, detail="creation failed")
    
    row = await execute_query(GET_TASK_BY_ID, (task_id,), fetch_one=True)
    if not row:
        raise HTTPException(status_code=404, detail="task created but query failed")
    
    return success(data=row, msg="Task created successfully")

@router.put("/{task_id}", response_model=ApiResponse[TaskResponse])
async def update_task(task_id: int, task: TaskUpdate):
    """Update an existing task by its ID and return the updated task.

    This endpoint verifies the task exists, applies the provided updates,
    and then returns the refreshed task record.
    """
    existing = await execute_query(GET_TASK_BY_ID, (task_id,), fetch_one=True)
    if not existing:
        raise HTTPException(status_code=404, detail="task not found")
    
    rows_affected = await execute_query(
        UPDATE_TASK,
        (
            task.name,
            task.plan_date,
            task.start_time,
            task.end_time,
            task_id
        )
    )
    
    if rows_affected == 0:
        raise HTTPException(status_code=500, detail="update failed")
    
    row = await execute_query(GET_TASK_BY_ID, (task_id,), fetch_one=True)
    return success(data=row, msg="Task updated successfully")

@router.patch("/{task_id}/toggle-done", response_model=ApiResponse[TaskResponse])
async def toggle_task_done(task_id: int, data: TaskToggleDone):
    """Set the completion status of a task and return the updated record.

    This endpoint updates the is_done flag for the specified task ID.
    It returns the task after the completion state has been changed.
    """
    existing = await execute_query(GET_TASK_BY_ID, (task_id,), fetch_one=True)
    if not existing:
        raise HTTPException(status_code=404, detail="task not found")
    
    rows_affected = await execute_query(
        TOGGLE_TASK_DONE,
        (data.is_done, task_id)
    )
    
    if rows_affected == 0:
        raise HTTPException(status_code=500, detail="update failed")
    
    row = await execute_query(GET_TASK_BY_ID, (task_id,), fetch_one=True)
    return success(data=row, msg="Task completion status updated successfully")

@router.delete("/{task_id}")
async def delete_task(task_id: int):
    """Update status of a single task identified by its ID.

    Returns HTTP 204 No Content when the task is deleted.
    If the task does not exist, it returns a 404 error.
    """
    rows_affected = await execute_query(DELETE_TASK, (task_id,))
    if rows_affected == 0:
        raise HTTPException(status_code=404, detail="task not found")
    return success(msg="Task deleted successfully")

@router.delete("/")
async def clear_done_tasks(
    plan_date: date = Query(..., description="need to delete all completed tasks for this date, YYYY-MM-DD")
):
    """Delete all completed tasks for a specific date.

    This endpoint removes every task that is marked done for the given plan_date.
    It returns HTTP 204 even if no completed tasks were found.
    """
    await execute_query(DELETE_DONE_TASKS, (plan_date,))
    return success(msg=f"All completed tasks for {plan_date} have been deleted successfully")