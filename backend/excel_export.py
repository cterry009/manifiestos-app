"""Genera el archivo Excel con el detalle de manifiestos y el acumulado mensual
pedido en el audio: fecha, origen, destino, valor total y anticipo, acumulados
mes a mes (del día 1 al 30/31 de cada mes)."""
import calendar
from io import BytesIO

import pandas as pd

COLUMN_LABELS = {
    'fecha_expedicion': 'Fecha',
    'manifiesto_no': 'Manifiesto No.',
    'empresa': 'Empresa',
    'origen': 'Origen',
    'destino': 'Destino',
    'valor_total': 'Valor Total',
    'valor_anticipo': 'Valor Anticipo',
    'saldo_a_pagar': 'Saldo a Pagar',
    'placa': 'Placa',
    'conductor': 'Conductor',
    'titular': 'Titular',
}

DETAIL_COLUMNS = [
    'fecha_expedicion', 'manifiesto_no', 'empresa', 'origen', 'destino',
    'valor_total', 'valor_anticipo', 'saldo_a_pagar', 'placa', 'conductor', 'titular',
]


def _monthly_summary(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=['Mes', 'Desde', 'Hasta', 'Cantidad Viajes', 'Valor Total', 'Valor Anticipo'])

    fechas = pd.to_datetime(df['fecha_expedicion'], errors='coerce')
    periodos = fechas.dt.to_period('M')

    grouped = df.assign(_periodo=periodos).groupby('_periodo').agg(
        cantidad_viajes=('manifiesto_no', 'count'),
        valor_total=('valor_total', 'sum'),
        valor_anticipo=('valor_anticipo', 'sum'),
    ).reset_index()

    grouped = grouped.sort_values('_periodo')
    grouped['Mes'] = grouped['_periodo'].dt.strftime('%Y-%m')
    grouped['Desde'] = grouped['_periodo'].apply(lambda p: p.start_time.strftime('%Y-%m-01'))
    grouped['Hasta'] = grouped['_periodo'].apply(
        lambda p: f"{p.year}-{p.month:02d}-{calendar.monthrange(p.year, p.month)[1]}"
    )

    return grouped.rename(columns={
        'cantidad_viajes': 'Cantidad Viajes',
        'valor_total': 'Valor Total',
        'valor_anticipo': 'Valor Anticipo',
    })[['Mes', 'Desde', 'Hasta', 'Cantidad Viajes', 'Valor Total', 'Valor Anticipo']]


def build_excel(records: list[dict]) -> bytes:
    df = pd.DataFrame(records)
    for col in DETAIL_COLUMNS:
        if col not in df.columns:
            df[col] = None

    detail_df = df[DETAIL_COLUMNS].rename(columns=COLUMN_LABELS)
    monthly_df = _monthly_summary(df)

    buffer = BytesIO()
    with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
        detail_df.to_excel(writer, sheet_name='Manifiestos', index=False)
        monthly_df.to_excel(writer, sheet_name='Acumulado Mensual', index=False)

        for sheet_name, sheet_df in (('Manifiestos', detail_df), ('Acumulado Mensual', monthly_df)):
            worksheet = writer.sheets[sheet_name]
            for i, column in enumerate(sheet_df.columns, start=1):
                max_len = max([len(str(column))] + [len(str(v)) for v in sheet_df[column].tolist()])
                worksheet.column_dimensions[worksheet.cell(row=1, column=i).column_letter].width = min(max_len + 4, 45)

    buffer.seek(0)
    return buffer.read()
