# FILE GUIDE: Utility script: sample data (run only when needed).
"""Optional synthetic sample records; creates books and events only."""
from datetime import date, timedelta
from dotenv import load_dotenv
from project.db import connect


# PURPOSE: Provide main functionality.
def main():
    """Main."""
    load_dotenv()
    with connect() as conn:
        admin=conn.execute('SELECT staff_id FROM "Staff" WHERE staff_role=%s AND is_active=TRUE ORDER BY staff_id LIMIT 1',('Library Administrator',)).fetchone()
        if not admin:
            raise SystemExit('Create an administrator first.')
        titles=[('9780141439600','Pride and Prejudice','Jane Austen',3,'Fiction'),('9780451524935','1984','George Orwell',2,'Fiction'),('9780140449136','The Odyssey','Homer',4,'Classics')]
        for isbn,title,author,copies,category in titles:
            conn.execute('''INSERT INTO "Book"(isbn,title,author,total_copies,catalogued_on,category,is_active)
              VALUES(%s,%s,%s,%s,CURRENT_DATE,%s,TRUE) ON DUPLICATE KEY UPDATE isbn=VALUES(isbn)''',(isbn,title,author,copies,category))
        existing=conn.execute('SELECT event_id FROM "EventM" WHERE event_title=%s',('Community Reading Club',)).fetchone()
        if not existing:
            conn.execute('''INSERT INTO "EventM"(staff_id,book_id,event_title,event_date,capacity,is_active)
              VALUES(%s,NULL,%s,%s,20,TRUE)''',(admin['staff_id'],'Community Reading Club',date.today()+timedelta(days=14)))
    print('Inserted demonstration books and one upcoming event.')

if __name__=='__main__':
    main()
