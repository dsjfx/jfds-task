import os
import aiomysql
from contextlib import asynccontextmanager
from config import Config
from dotenv import load_dotenv
from jfds_task.utils.sql_debugger import debug_sql

# Parse a .env file and then load all the variables found as 
# environment variables.
load_dotenv()

# Database configuration dictionary that reads values from 
# environment variables. If the environment variable is not 
# set, it falls back to a default value.
DB_CONFIG = {
  "host": os.getenv("DB_HOST", "localhost"),
  "port": int(os.getenv("DB_PORT", 3306)),
  "user": os.getenv("DB_USER", "root"),
  "password": os.getenv("DB_PASSWORD", "123456"),
  "db": os.getenv("DB_NAME", "todo_db"),
  "autocommit": True,
}

# Global variable to hold the connection pool instance.
pool = None

@asynccontextmanager
async def transaction():
    """
    Transaction context manager for executing multiple SQL statements
    in a single transaction. If an exception occurs, the transaction is
    rolled back; otherwise, it is committed.
    Usage:
        async with transaction() as cursor:
            await cursor.execute("SQL STATEMENT", params)
    """
    pool = await get_pool()
    async with pool.acquire() as conn:
        # Disable autocommit to allow for transaction control
        await conn.autocommit(False)

        async with conn.cursor(aiomysql.DictCursor) as cursor:
            try:
                yield cursor
                # commit the transaction if no exceptions occurred
                await conn.commit()
            except Exception:
                # rollback the transaction if an exception occurred
                await conn.rollback()
                raise
            finally:
                # ensure autocommit is restored to True after the transaction
                await conn.autocommit(True)


async def get_pool():
    """
    Creates or retrieves a global MySQL connection pool.
    Creating a connection pool is expensive, so this ensures only 
    one pool exists for the entire application lifecycle.
    """
    # Uses a global variable pool to maintain a single connection 
    # pool instance
    global pool
    # If pool is None (not yet created), it creates a new pool using 
    # aiomysql.create_pool()
    if pool is None:
        # The pool configuration comes from DB_CONFIG (presumably a 
        # dictionary with host, user, password, database, etc.)
        pool = await aiomysql.create_pool(
            **DB_CONFIG,
            minsize=1,
            maxsize=10
        )
    # Returns the existing or newly created pool
    return pool


async def close_pool():
    """
    Properly shuts down the database connection pool.
    Call this when your application is shutting down to ensure all 
    database connections are properly released.
    """
    # Uses a global variable pool 
    global pool
    # Checks if the pool exists
    if pool:
        # Calls close() to stop accepting new connections
        pool.close()
        # Uses wait_closed() to wait for all existing connections to close
        await pool.wait_closed()
        # Sets None to allow re-creation later
        pool = None
        print("✅ The database connection pool has been closed.")


@debug_sql(enabled=Config.SQL_DEBUG)
async def execute_query(sql: str, params: tuple = None, fetch_one: bool = False):
    """
    A generic function to execute any SQL query (SELECT, INSERT, 
    UPDATE, DELETE, etc.).
    Parameters:
      sql:        The SQL query string
      params:     Optional tuple of parameters to safely substitute 
                  into the query (prevents SQL injection)
      fetch_one:  Boolean flag, if True returns a single row, if 
                  False returns all rows
    
    """
    # print full sql with params, for debug only.
    # print(f"Full SQL: {sql % params}")
    
    # Gets the connection pool via get_pool()
    pool = await get_pool()
    # Acquires a connection from the pool
    async with pool.acquire() as conn:
        # Creates a cursor with DictCursor (returns results as 
        # dictionaries with column names as keys)
        async with conn.cursor(aiomysql.DictCursor) as cursor:
            # Executes the SQL with parameters
            await cursor.execute(sql, params)
            # If SELECT:
            if sql.strip().upper().startswith("SELECT"):
                # Returns fetchone() (single row dict) if fetch_one=True
                if fetch_one:
                    return await cursor.fetchone()
                # Returns fetchall() (list of dicts) otherwise
                return await cursor.fetchall()
            # If non-SELECT (INSERT/UPDATE/DELETE): 
            # Returns rowcount (number of affected rows)
            else:
                return cursor.rowcount


@debug_sql(enabled=Config.SQL_DEBUG)
async def execute_insert(sql: str, params: tuple = None):
    """
    Specifically handles INSERT operations and returns the 
    auto-increment ID of the newly inserted row.
    Parameters:
      sql:    The INSERT SQL query string
      params: Optional tuple of parameters
    """
    # Gets the connection pool via get_pool()
    pool = await get_pool()
    # Acquires a connection from the pool
    async with pool.acquire() as conn:
        # Creates a cursor with DictCursor
        async with conn.cursor(aiomysql.DictCursor) as cursor:
            # Executes the INSERT query
            await cursor.execute(sql, params)
            # Immediately executes the SQL to get the auto-generated ID
            await cursor.execute("SELECT LAST_INSERT_ID() as id")
            result = await cursor.fetchone()
            # Returns the ID, or None if no ID was generated
            return result["id"] if result else None