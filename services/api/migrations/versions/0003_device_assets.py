"""Rename simulated devices while retaining session history and alert relationships."""
import re

from alembic import op
import sqlalchemy as sa

revision = '0003'
down_revision = '0002'
branch_labels = None
depends_on = None


def rename_id(value, reverse=False):
    pairs = [('motor', 'pc'), ('pump', 'touchscreen-board')]
    for old, new in pairs:
        if reverse:
            old, new = new, old
        if isinstance(value, str) and re.fullmatch(re.escape(old) + r'-\d+(?:-\d+)?', value):
            return new + value[len(old):]
    return value


def transform(value, reverse=False):
    if isinstance(value, list):
        return [transform(item, reverse) for item in value]
    if not isinstance(value, dict):
        return value
    result = {}
    types = {'motor': 'pc', 'pump': 'touchscreen_board'}
    names = {'Motor': 'PC', 'Pump': 'Touchscreen Board'}
    if reverse:
        types = {v: k for k, v in types.items()}
        names = {v: k for k, v in names.items()}
    for key, item in value.items():
        if key in ('id', 'asset_id'):
            item = rename_id(item, reverse)
        elif key == 'equipment_type':
            item = types.get(item, item)
        elif key == 'name' and isinstance(item, str):
            for old, new in names.items():
                if re.fullmatch(re.escape(old) + r' \d+', item):
                    item = new + item[len(old):]
                    break
        else:
            item = transform(item, reverse)
        result[rename_id(key, reverse)] = item
    return result


def migrate(reverse=False):
    connection = op.get_bind()
    metadata = sa.MetaData()
    specs = {
        'monitoring_sessions': ([], ['checkpoint']),
        'asset_twins': (['asset_id'], ['snapshot', 'runtime']),
        'readings': (['asset_id'], ['observation']),
        'alerts': (['id'], ['payload']),
        'event_log': ([], ['payload']),
    }
    for name, (identifiers, payloads) in specs.items():
        table = sa.Table(name, metadata, autoload_with=connection)
        # History/event tables page by stable keys; snapshot mutable keys before renaming.
        keys = list(table.primary_key.columns)
        changing_key = any(key.name in identifiers for key in keys)
        last = None
        while True:
            query = sa.select(table).order_by(*keys)
            if not changing_key:
                query = query.limit(500)
            if last is not None:
                query = query.where(sa.tuple_(*keys) > sa.tuple_(*last))
            rows = connection.execute(query).mappings().all()
            if not rows:
                break
            for row in rows:
                values = {key: rename_id(row[key], reverse) for key in identifiers}
                values.update({key: transform(row[key], reverse) for key in payloads})
                if any(values[key] != row[key] for key in values):
                    connection.execute(table.update().where(sa.and_(*[key == row[key.name] for key in keys])).values(**values))
            last = tuple(row[key.name] for key in keys)
            if changing_key or len(rows) < 500:
                break


def upgrade():
    migrate()


def downgrade():
    migrate(reverse=True)
