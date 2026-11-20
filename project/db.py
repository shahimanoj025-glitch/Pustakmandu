# FILE GUIDE: Database layer: opens MySQL connections, executes safe parameterised queries, and commits or rolls back transactions.
"""MySQL data layer; parameterised queries, dictionary rows and transactions."""
from contextlib import contextmanager
import os
import re
import pymysql
from pymysql.cursors import DictCursor

class QueryCursor:
    # PURPOSE: Provide   init   functionality.
    def __init__(self, cursor, return_column=None):
        """Wrap a database cursor and expose the inserted row ID when requested."""
        self._cur=cursor
        self._return_column=return_column
        self.rowcount=cursor.rowcount
        self.lastrowid=cursor.lastrowid
    # PURPOSE: Provide fetchone functionality.
    def fetchone(self):
        """Return one row, or a generated ID for INSERT ... RETURNING."""
        if self._return_column:
            return {self._return_column:self.lastrowid}
        return self._cur.fetchone()
    # PURPOSE: Provide fetchall functionality.
    def fetchall(self):
        """Return all query rows."""
        return self._cur.fetchall()

class ConnectionAdapter:
    # PURPOSE: Provide   init   functionality.
    def __init__(self, raw):
        """Wrap a database cursor and expose the inserted row ID when requested."""
        self.raw=raw
    # PURPOSE: Run an INSERT, UPDATE, DELETE or stored-procedure statement.
    def execute(self, sql, params=()):
        # Translate the old project's INSERT ... RETURNING id pattern.
        # MySQL does not implement PostgreSQL RETURNING for INSERT.
        match=re.search(r'\s+RETURNING\s+(\w+)\s*$',sql,re.I)
        column=match.group(1) if match else None
        if match: sql=sql[:match.start()]
        sql=re.sub(r'"(Staff|Book|Member|Fine|EventM|EventR)"',r'`\1`',sql)
        sql=re.sub(r'\bILIKE\b','LIKE',sql,flags=re.I)
        cur=self.raw.cursor()
        try:
            cur.execute(sql,params)
        except Exception:
            cur.close()
            raise
        return QueryCursor(cur,column)

# PURPOSE: Use environment variables to open MySQL; commit successful work and roll back failures.
@contextmanager
def connect():
    """Open a connection; commit on success and roll back on error."""
    raw=pymysql.connect(
        host=os.getenv('MYSQL_HOST','127.0.0.1'),
        port=int(os.getenv('MYSQL_PORT','3306')),
        user=os.getenv('MYSQL_USER','root'),
        password=os.getenv('MYSQL_PASSWORD',''),
        database=os.getenv('MYSQL_DATABASE','pustakmandu'),
        charset='utf8mb4',
        cursorclass=DictCursor,
        autocommit=False,
        connect_timeout=5,
    )
    conn=ConnectionAdapter(raw)
    try:
        yield conn
        raw.commit()
    except Exception:
        raw.rollback()
        raise
    finally:
        raw.close()

# PURPOSE: Fetch every matching row for a list or search screen.
def all_rows(sql, params=()):
    """Run a SELECT and return all matching rows."""
    with connect() as conn:
        return conn.execute(sql,params).fetchall()

# PURPOSE: Fetch a single matching record, or None when absent.
def one_row(sql, params=()):
    """Run a SELECT and return its first row."""
    with connect() as conn:
        return conn.execute(sql,params).fetchone()

# PURPOSE: Run an INSERT, UPDATE, DELETE or stored-procedure statement.
def execute(sql, params=(), returning=False):
    """Run a write query and return its row count or inserted ID."""
    with connect() as conn:
        cur=conn.execute(sql,params)
        return cur.fetchone() if returning else cur.rowcount

# PURPOSE: Call a stored procedure and return the new row identifier.
def procedure_id(name, params):
    """Run a stored procedure with a trailing OUT id in the same transaction."""
    if name not in ('sp_issue_loan','sp_register_event'):
        raise ValueError('Unrecognised procedure')
    placeholders=','.join(['%s']*len(params)+['@result_id'])
    with connect() as conn:
        conn.execute(f'CALL {name}({placeholders})',params)
        row=conn.execute('SELECT @result_id AS id').fetchone()
        return row['id']
