import { useEffect, useState } from 'react'
import type { ManifiestoFilters, ReportResponse, ReportRow } from '../types'
import { getReport } from '../api'

interface Props {
  filters: ManifiestoFilters
}

function money(v: number) {
  return v.toLocaleString('es-CO', { style: 'currency', currency: 'COP', maximumFractionDigits: 0 })
}

function ReportTable({ title, rows }: { title: string; rows: ReportRow[] }) {
  return (
    <div>
      <h3>{title}</h3>
      {rows.length === 0 ? (
        <p className="empty">Sin datos para estos filtros.</p>
      ) : (
        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th></th>
                <th>Viajes</th>
                <th>Valor total</th>
                <th>Anticipo</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.grupo}>
                  <td>{r.grupo}</td>
                  <td className="tabular">{r.viajes}</td>
                  <td className="tabular">{money(r.valor_total)}</td>
                  <td className="tabular">{money(r.valor_anticipo)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}

export default function Reporte({ filters }: Props) {
  const [report, setReport] = useState<ReportResponse>({ por_conductor: [], por_placa: [] })

  useEffect(() => {
    getReport(filters).then(setReport)
  }, [filters])

  return (
    <div className="panel report-tables">
      <ReportTable title="Por conductor" rows={report.por_conductor} />
      <ReportTable title="Por placa" rows={report.por_placa} />
    </div>
  )
}
