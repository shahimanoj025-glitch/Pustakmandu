# PustakMandu: one-file MySQL Workbench setup

1. Install MySQL Server 8 and open MySQL Workbench.
2. Make a local MySQL connection. Do **not** use a populated `pustakmandu` database.
3. Open `sql/01_RUN_THIS_ON_NEW_DATABASE.sql` and run the entire file (Execute All).
4. Refresh Schemas and expand `pustakmandu` to see the application tables and views.
5. Fill in your own `.env` from `.env.example`; never share actual passwords.
6. From the folder with `run.py`, run `python -m pip install -r requirements.txt`, then `python -m flask --app run.py run --host=127.0.0.1 --port=5055 --no-debug`.

**How to explain the SQL:** `CREATE DATABASE` creates the database; `CREATE TABLE` creates storage; `INSERT` adds demo records; `CREATE VIEW` prepares availability queries; `CREATE PROCEDURE` stores reusable operations that Flask can call. `FOREIGN KEY` keeps relationships valid, while `CHECK` and `UNIQUE` help enforce data rules.

**Warning:** The file contains `DROP TABLE` and so replaces records in an existing database. Demo data comes from the November 17 snapshot, not a live copy of any later Workbench changes. Original export contains example account/member information: review it for privacy before sharing beyond your team.
