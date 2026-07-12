import os
import aiomysql
from dotenv import load_dotenv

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

async def execute_query(sql: str, params: tuple = None, fetch_one: bool = False, conn=None):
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
    # Gets the connection pool via get_pool()
    pool = await get_pool()

    if conn is None:
        # Acquires a connection from the pool
        async with pool.acquire() as conn:
            return await _execute_query_internal(conn, sql, params, fetch_one)
    else:
        # If a connection is provided, it uses that connection directly
        return await _execute_query_internal(conn, sql, params, fetch_one)
        
            
async def _execute_query_internal(conn, sql: str, params: tuple = None, fetch_one: bool = False):
    """
    Internal helper function to execute a SQL query using a given
    connection. This is separated to allow reusing the same connection
    for multiple queries in a transaction.
    Parameters:
      conn:       An active database connection
      sql:        The SQL query string
      params:     Optional tuple of parameters to safely substitute
                  into the query (prevents SQL injection)
      fetch_one:  Boolean flag, if True returns a single row, if
                  False returns all rows
    """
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

async def execute_insert(sql: str, params: tuple = None, conn=None):
    """
    Specifically handles INSERT operations and returns the 
    auto-increment ID of the newly inserted row.
    Parameters:
      sql:    The INSERT SQL query string
      params: Optional tuple of parameters
    """
    # Gets the connection pool via get_pool()
    pool = await get_pool()

    if conn is None:
        # Acquires a connection from the pool
        async with pool.acquire() as conn:
            return await _execute_insert_internal(conn, sql, params)
    else:
        # If a connection is provided, it uses that connection directly
        return await _execute_insert_internal(conn, sql, params)
        
        
async def _execute_insert_internal(conn, sql: str, params: tuple = None):
    """
    Internal helper function to execute an INSERT query using a given
    connection. This is separated to allow reusing the same connection
    for multiple queries in a transaction.
    Parameters:
      conn:   An active database connection
      sql:    The INSERT SQL query string
      params: Optional tuple of parameters
    """
    async with conn.cursor(aiomysql.DictCursor) as cursor:
        # Executes the INSERT query
        await cursor.execute(sql, params)
        # Immediately executes the SQL to get the auto-generated ID
        await cursor.execute("SELECT LAST_INSERT_ID() as id")
        result = await cursor.fetchone()
        # Returns the ID, or None if no ID was generated
        return result["id"] if result else None 