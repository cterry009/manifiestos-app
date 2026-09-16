import os
import secrets
import sqlite3
from contextlib import contextmanager
from datetime import date, datetime, timedelta

DB_PATH = os.environ.get('MANIFIESTOS_DB_PATH', os.path.join(os.path.dirname(__file__), 'data', 'manifiestos.db'))

SCHEMA = """
CREATE TABLE IF NOT EXISTS manifiestos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    archivo_original TEXT NOT NULL,
    manifiesto_no TEXT,
    nit_empresa TEXT,
    empresa TEXT,
    autorizacion TEXT,
    fecha_expedicion TEXT,
    origen TEXT,
    destino TEXT,
    valor_total REAL,
    valor_anticipo REAL,
    valor_neto REAL,
    saldo_a_pagar REAL,
    placa TEXT,
    conductor TEXT,
    titular TEXT,
    creado_en TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS usuarios (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    creado_en TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS sesiones (
    token TEXT PRIMARY KEY,
    usuario_id INTEGER NOT NULL,
    creado_en TEXT DEFAULT (datetime('now')),
    expira_en TEXT NOT NULL
);
"""

# Columnas añadidas después de la versión inicial: se agregan con ALTER TABLE si
# faltan, para que una base de datos existente se migre sin perder datos.
ADDITIVE_COLUMNS = {
    'soat_compania': 'TEXT',
    'soat_poliza': 'TEXT',
    'soat_vencimiento': 'TEXT',
}


def get_connection():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def _migrate_additive_columns(conn: sqlite3.Connection):
    existing = {row['name'] for row in conn.execute('PRAGMA table_info(manifiestos)').fetchall()}
    for column, col_type in ADDITIVE_COLUMNS.items():
        if column not in existing:
            conn.execute(f'ALTER TABLE manifiestos ADD COLUMN {column} {col_type}')


def init_db():
    with get_connection() as conn:
        conn.executescript(SCHEMA)
        _migrate_additive_columns(conn)
        conn.commit()


@contextmanager
def db_session():
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


FIELDS = [
    'archivo_original', 'manifiesto_no', 'nit_empresa', 'empresa', 'autorizacion',
    'fecha_expedicion', 'origen', 'destino', 'valor_total', 'valor_anticipo',
    'valor_neto', 'saldo_a_pagar', 'placa', 'conductor', 'titular',
    'soat_compania', 'soat_poliza', 'soat_vencimiento',
]


def insert_manifiesto(data: dict) -> int:
    values = [data.get(f) for f in FIELDS]
    placeholders = ', '.join(['?'] * len(FIELDS))
    columns = ', '.join(FIELDS)
    with db_session() as conn:
        cur = conn.execute(f'INSERT INTO manifiestos ({columns}) VALUES ({placeholders})', values)
        return cur.lastrowid


def update_manifiesto(manifiesto_id: int, data: dict):
    set_clause = ', '.join([f'{f} = ?' for f in FIELDS])
    values = [data.get(f) for f in FIELDS] + [manifiesto_id]
    with db_session() as conn:
        conn.execute(f'UPDATE manifiestos SET {set_clause} WHERE id = ?', values)


def delete_manifiesto(manifiesto_id: int):
    with db_session() as conn:
        conn.execute('DELETE FROM manifiestos WHERE id = ?', (manifiesto_id,))


def _filter_clause(desde: str | None = None, hasta: str | None = None,
                    placa: str | None = None, conductor: str | None = None):
    clauses = []
    params: list = []
    if desde:
        clauses.append('fecha_expedicion >= ?')
        params.append(desde)
    if hasta:
        clauses.append('fecha_expedicion <= ?')
        params.append(hasta)
    if placa:
        clauses.append('placa LIKE ? COLLATE NOCASE')
        params.append(f'%{placa}%')
    if conductor:
        clauses.append('conductor LIKE ? COLLATE NOCASE')
        params.append(f'%{conductor}%')
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ''
    return where, params


def list_manifiestos(desde: str | None = None, hasta: str | None = None,
                      placa: str | None = None, conductor: str | None = None):
    where, params = _filter_clause(desde, hasta, placa, conductor)
    with db_session() as conn:
        rows = conn.execute(f'SELECT * FROM manifiestos {where} ORDER BY fecha_expedicion DESC, id DESC', params).fetchall()
        return [dict(r) for r in rows]


def get_manifiesto(manifiesto_id: int):
    with db_session() as conn:
        row = conn.execute('SELECT * FROM manifiestos WHERE id = ?', (manifiesto_id,)).fetchone()
        return dict(row) if row else None


def find_by_manifiesto_no(manifiesto_no: str | None):
    if not manifiesto_no:
        return None
    with db_session() as conn:
        row = conn.execute('SELECT * FROM manifiestos WHERE manifiesto_no = ?', (manifiesto_no,)).fetchone()
        return dict(row) if row else None


def report_by_conductor_y_placa(desde: str | None = None, hasta: str | None = None,
                                 placa: str | None = None, conductor: str | None = None):
    where, params = _filter_clause(desde, hasta, placa, conductor)

    def _grouped(column: str):
        query = f"""
            SELECT COALESCE(NULLIF(TRIM({column}), ''), 'Sin dato') AS grupo,
                   COUNT(*) AS viajes,
                   COALESCE(SUM(valor_total), 0) AS valor_total,
                   COALESCE(SUM(valor_anticipo), 0) AS valor_anticipo
            FROM manifiestos {where}
            GROUP BY grupo
            ORDER BY valor_total DESC
        """
        return query

    with db_session() as conn:
        por_conductor = conn.execute(_grouped('conductor'), params).fetchall()
        por_placa = conn.execute(_grouped('placa'), params).fetchall()
        return {
            'por_conductor': [dict(r) for r in por_conductor],
            'por_placa': [dict(r) for r in por_placa],
        }


def soat_expirando(dias: int = 30) -> list[dict]:
    """Placas cuyo SOAT (del manifiesto más reciente de cada una) vence dentro de
    `dias` días, incluyendo los ya vencidos (dias_restantes negativo)."""
    query = """
        WITH ultimos AS (
            SELECT placa, soat_compania, soat_poliza, soat_vencimiento, fecha_expedicion,
                   ROW_NUMBER() OVER (PARTITION BY placa ORDER BY fecha_expedicion DESC, id DESC) AS rn
            FROM manifiestos
            WHERE placa IS NOT NULL AND TRIM(placa) != ''
                  AND soat_vencimiento IS NOT NULL AND TRIM(soat_vencimiento) != ''
        )
        SELECT placa, soat_compania, soat_poliza, soat_vencimiento
        FROM ultimos
        WHERE rn = 1
    """
    with db_session() as conn:
        rows = conn.execute(query).fetchall()

    hoy = date.today()
    resultado = []
    for row in rows:
        try:
            vencimiento = datetime.strptime(row['soat_vencimiento'], '%Y-%m-%d').date()
        except (ValueError, TypeError):
            continue
        dias_restantes = (vencimiento - hoy).days
        if dias_restantes <= dias:
            resultado.append({
                'placa': row['placa'],
                'soat_compania': row['soat_compania'],
                'soat_poliza': row['soat_poliza'],
                'soat_vencimiento': row['soat_vencimiento'],
                'dias_restantes': dias_restantes,
            })
    resultado.sort(key=lambda r: r['dias_restantes'])
    return resultado


# --- Usuarios y sesiones (login) ---

def count_users() -> int:
    with db_session() as conn:
        return conn.execute('SELECT COUNT(*) AS c FROM usuarios').fetchone()['c']


def get_user_by_username(username: str):
    with db_session() as conn:
        row = conn.execute('SELECT * FROM usuarios WHERE username = ?', (username,)).fetchone()
        return dict(row) if row else None


def create_user(username: str, password_hash: str):
    with db_session() as conn:
        existing = conn.execute('SELECT id FROM usuarios WHERE username = ?', (username,)).fetchone()
        if existing:
            conn.execute('UPDATE usuarios SET password_hash = ? WHERE id = ?', (password_hash, existing['id']))
        else:
            conn.execute('INSERT INTO usuarios (username, password_hash) VALUES (?, ?)', (username, password_hash))


def create_session(usuario_id: int, ttl_seconds: int) -> str:
    token = secrets.token_urlsafe(32)
    expira_en = (datetime.utcnow() + timedelta(seconds=ttl_seconds)).isoformat()
    with db_session() as conn:
        conn.execute(
            'INSERT INTO sesiones (token, usuario_id, expira_en) VALUES (?, ?, ?)',
            (token, usuario_id, expira_en),
        )
    return token


def get_user_by_session(token: str):
    with db_session() as conn:
        row = conn.execute(
            '''
            SELECT u.id, u.username FROM sesiones s
            JOIN usuarios u ON u.id = s.usuario_id
            WHERE s.token = ? AND s.expira_en > ?
            ''',
            (token, datetime.utcnow().isoformat()),
        ).fetchone()
        return dict(row) if row else None


def delete_session(token: str):
    with db_session() as conn:
        conn.execute('DELETE FROM sesiones WHERE token = ?', (token,))
