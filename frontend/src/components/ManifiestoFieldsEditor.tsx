import type { Manifiesto } from '../types'

export const EDITABLE_FIELDS: (keyof Manifiesto)[] = [
  'fecha_expedicion', 'origen', 'destino', 'valor_total', 'valor_anticipo',
  'saldo_a_pagar', 'empresa', 'placa', 'conductor',
  'soat_compania', 'soat_poliza', 'soat_vencimiento',
]

export const FIELD_LABELS: Record<string, string> = {
  fecha_expedicion: 'Fecha',
  origen: 'Origen',
  destino: 'Destino',
  valor_total: 'Valor total',
  valor_anticipo: 'Valor anticipo',
  saldo_a_pagar: 'Saldo a pagar',
  empresa: 'Empresa',
  placa: 'Placa',
  conductor: 'Conductor',
  soat_compania: 'Aseguradora SOAT',
  soat_poliza: 'Póliza SOAT',
  soat_vencimiento: 'SOAT vence',
}

interface Props {
  value: Manifiesto
  onChange: (field: keyof Manifiesto, value: string) => void
}

export default function ManifiestoFieldsEditor({ value, onChange }: Props) {
  return (
    <div className="result-card__grid">
      {EDITABLE_FIELDS.map((field) => (
        <label key={field} className="field">
          <span>{FIELD_LABELS[field]}</span>
          <input
            value={(value[field] as string | number) ?? ''}
            onChange={(e) => onChange(field, e.target.value)}
          />
        </label>
      ))}
    </div>
  )
}
