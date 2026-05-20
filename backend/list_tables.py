from django.db import connection
cursor = connection.cursor()
cursor.execute("SELECT table_name FROM information_schema.tables WHERE table_schema = 'public' AND table_name LIKE 'presupuest%' ORDER BY table_name")
for row in cursor.fetchall():
    print(row[0])
