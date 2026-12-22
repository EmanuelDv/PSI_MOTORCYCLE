"""Activa la seguridad por filas en todas las tablas de public, también las de Django."""

from django.core.management.base import BaseCommand
from django.db import connection

SQL = """
do $$
declare t record;
begin
  for t in select tablename from pg_tables
           where schemaname = 'public' and tableowner = current_user and not rowsecurity
  loop
    execute format('alter table public.%I enable row level security', t.tablename);
  end loop;
end $$;
"""


class Command(BaseCommand):
    help = __doc__

    def handle(self, **options):
        with connection.cursor() as cursor:
            cursor.execute(SQL)
