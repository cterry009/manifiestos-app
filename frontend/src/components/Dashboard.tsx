import { useEffect, useMemo, useState } from 'react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { DownloadSimple, PencilSimple, ShieldWarning, X } from '@phosphor-icons/react'
import type { Manifiesto, ManifiestoFilters, SoatAlerta } from '../types'
import { deleteManifiesto, excelExportUrl, getSoatAlertas, updateManifiesto } from '../api'
import ManifiestoFieldsEditor from './ManifiestoFieldsEditor'

interface Props {
  manifiestos: Manifiesto[]
  filters: ManifiestoFilters
  onFiltersChange: (filters: ManifiestoFilters) => void
  onChange: () => void
}

function money(v: number | null) {
  if (v === null || v === undefined) return '-'
  return v.toLocaleString('es-CO', { style: 'currency', currency: 'COP', maximumFractionDigits: 0 })
}

function monthKey(fecha: string | null): string {
  if (!fecha) return 'Sin fecha'
  return fecha.slice(0, 7)
}

function todayISO(): string {
  const d = new Date()
  const mm = String(d.getMonth() + 1).padStart(2, '0')
  const dd = String(d.getDate()).padStart(2, '0')
  return `${d.getFullYear()}-${mm}-${dd}`
}

const TABLE_COLUMN_COUNT = 8

export default function Dashboard({ manifiestos, filters, onFiltersChange, onChange }: Props) {
  const [confirmingDelete, setConfirmingDelete] = useState<number | null>(null)
  const [editingId, setEditingId] = useState<number | null>(null)
  const [editDraft, setEditDraft] = useState<Manifiesto | null>(null)
  const [placaInput, setPlacaInput] = useState(filters.placa ?? '')
  const [conductorInput, setConductorInput] = useState(filters.conductor ?? '')
  const [soatAlertas, setSoatAlertas] = useState<SoatAlerta[]>([])

  useEffect(() => {
    getSoatAlertas().then(setSoatAlertas)
  }, [manifiestos])

  useEffect(() => {
    const handle = setTimeout(() => {
      if (placaInput !== (filters.placa ?? '') || conductorInput !== (filters.conductor ?? '')) {
        onFiltersChange({ ...filters, placa: placaInput || undefined, conductor: conductorInput || undefined })
      }
    }, 400)
    return () => clearTimeout(handle)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [placaInput, conductorInput])

  const hasActiveFilters = Boolean(filters.desde || filters.hasta || filters.placa || filters.conductor)

  function clearFilters() {
    setPlacaInput('')
    setConductorInput('')
    onFiltersChange({})
  }

  const monthlyData = useMemo(() => {
    const grouped: Record<string, { mes: string; valor_total: number; valor_anticipo: number; viajes: number }> = {}
    for (const m of manifiestos) {
      const key = monthKey(m.fecha_expedicion)
      if (!grouped[key]) grouped[key] = { mes: key, valor_total: 0, valor_anticipo: 0, viajes: 0 }
      grouped[key].valor_total += m.valor_total ?? 0
      grouped[key].valor_anticipo += m.valor_anticipo ?? 0
      grouped[key].viajes += 1
    }
    return Object.values(grouped).sort((a, b) => a.mes.localeCompare(b.mes))
  }, [manifiestos])

  const totals = useMemo(() => {
    return manifiestos.reduce(
      (acc, m) => {
        acc.valor_total += m.valor_total ?? 0
        acc.valor_anticipo += m.valor_anticipo ?? 0
        acc.saldo += m.saldo_a_pagar ?? 0
        return acc
      },
      { valor_total: 0, valor_anticipo: 0, saldo: 0 },
    )
  }, [manifiestos])

  async function handleDelete(id: number) {
    await deleteManifiesto(id)
    setConfirmingDelete(null)
    onChange()
  }

  function startEdit(m: Manifiesto) {
    setEditingId(m.id)
    setEditDraft({ ...m })
  }

  function cancelEdit() {
    setEditingId(null)
    setEditDraft(null)
  }

  async function saveEditRow() {
    if (!editDraft) return
    await updateManifiesto(editDraft.id, editDraft)
    setEditingId(null)
    setEditDraft(null)
    onChange()
  }

  return (
    <div className="dashboard">
      <div className="stat-row">
        <div className="stat-card">
          <span className="stat-card__label">Manifiestos</span>
          <span className="stat-card__value tabular">{manifiestos.length}</span>
        </div>
        <div className="stat-card">
          <span className="stat-card__label">Valor total</span>
          <span className="stat-card__value tabular">{money(totals.valor_total)}</span>
        </div>
        <div className="stat-card">
          <span className="stat-card__label">Anticipos</span>
          <span className="stat-card__value tabular">{money(totals.valor_anticipo)}</span>
        </div>
        <div className="stat-card">
          <span className="stat-card__label">Saldo pendiente</span>
          <span className="stat-card__value tabular">{money(totals.saldo)}</span>
        </div>
      </div>

      {soatAlertas.length > 0 && (
        <div className="soat-banner">
          <ShieldWarning size={20} weight="fill" />
          <div>
            <strong>
              {soatAlertas.length === 1 ? '1 vehículo con SOAT por vencer' : `${soatAlertas.length} vehículos con SOAT por vencer`}
            </strong>
            <ul>
              {soatAlertas.map((a) => (
                <li key={a.placa}>
                  {a.placa} — {a.dias_restantes < 0 ? 'vencido hace' : 'vence en'} {Math.abs(a.dias_restantes)} día(s) ({a.soat_vencimiento})
                </li>
              ))}
            </ul>
          </div>
        </div>
      )}

      <div className="panel">
        <div className="panel__header">
          <h3>Filtros</h3>
          {hasActiveFilters && (
            <button className="link-button" onClick={clearFilters}>Limpiar filtros</button>
          )}
        </div>
        <div className="filter-bar">
          <label className="field">
            <span>Desde</span>
            <input
              type="date"
              value={filters.desde ?? ''}
              onChange={(e) => onFiltersChange({ ...filters, desde: e.target.value || undefined })}
            />
          </label>
          <label className="field">
            <span className="field__label-row">
              Hasta
              <button
                type="button"
                className="field__quick-action"
                onClick={() => onFiltersChange({ ...filters, hasta: todayISO() })}
              >
                Hoy
              </button>
            </span>
            <input
              type="date"
              value={filters.hasta ?? ''}
              onChange={(e) => onFiltersChange({ ...filters, hasta: e.target.value || undefined })}
            />
          </label>
          <label className="field">
            <span>Placa</span>
            <input value={placaInput} onChange={(e) => setPlacaInput(e.target.value)} placeholder="Todas" />
          </label>
          <label className="field">
            <span>Conductor</span>
            <input value={conductorInput} onChange={(e) => setConductorInput(e.target.value)} placeholder="Todos" />
          </label>
        </div>
      </div>

      <div className="panel">
        <div className="panel__header">
          <h3>Acumulado mensual</h3>
          <a className="primary-button" href={excelExportUrl(filters)}>
            <DownloadSimple size={16} weight="bold" />
            Descargar Excel
          </a>
        </div>
        {monthlyData.length === 0 ? (
          <p className="empty">
            {hasActiveFilters ? 'Ningún manifiesto coincide con estos filtros.' : 'Sube un manifiesto para ver el acumulado.'}
          </p>
        ) : (
          <div style={{ width: '100%', height: 280 }}>
            <ResponsiveContainer>
              <BarChart data={monthlyData}>
                <CartesianGrid strokeDasharray="3 3" opacity={0.2} />
                <XAxis dataKey="mes" />
                <YAxis tickFormatter={(v) => `${(v / 1_000_000).toFixed(0)}M`} />
                <Tooltip formatter={(value) => money(Number(value))} />
                <Legend />
                <Bar dataKey="valor_total" name="Valor total" fill="#c2410c" radius={[4, 4, 0, 0]} />
                <Bar dataKey="valor_anticipo" name="Anticipo" fill="#fb923c" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}
      </div>

      <div className="panel">
        <h3>Manifiestos</h3>
        {manifiestos.length === 0 ? (
          <p className="empty">
            {hasActiveFilters ? 'Ningún manifiesto coincide con estos filtros.' : 'Aún no has subido manifiestos.'}
          </p>
        ) : (
          <div className="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>Fecha</th>
                  <th>No.</th>
                  <th>Origen</th>
                  <th>Destino</th>
                  <th>Valor total</th>
                  <th>Anticipo</th>
                  <th>Saldo</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {manifiestos.map((m) =>
                  editingId === m.id && editDraft ? (
                    <tr key={m.id}>
                      <td colSpan={TABLE_COLUMN_COUNT}>
                        <div className="row-editor">
                          <ManifiestoFieldsEditor
                            value={editDraft}
                            onChange={(field, value) => setEditDraft({ ...editDraft, [field]: value })}
                          />
                          <div className="result-card__footer">
                            <button className="secondary-button" onClick={cancelEdit}>Cancelar</button>
                            <button className="primary-button" onClick={saveEditRow}>Guardar</button>
                          </div>
                        </div>
                      </td>
                    </tr>
                  ) : (
                    <tr key={m.id}>
                      <td className="tabular">{m.fecha_expedicion ?? '-'}</td>
                      <td className="tabular">{m.manifiesto_no ?? '-'}</td>
                      <td>{m.origen ?? '-'}</td>
                      <td>{m.destino ?? '-'}</td>
                      <td className="tabular">{money(m.valor_total)}</td>
                      <td className="tabular">{money(m.valor_anticipo)}</td>
                      <td className="tabular">{money(m.saldo_a_pagar)}</td>
                      <td>
                        {confirmingDelete === m.id ? (
                          <span className="confirm-delete">
                            <button onClick={() => handleDelete(m.id)}>Sí</button>
                            <button onClick={() => setConfirmingDelete(null)}>No</button>
                          </span>
                        ) : (
                          <span className="row-actions">
                            <button className="icon-button" onClick={() => startEdit(m)} aria-label="Editar">
                              <PencilSimple size={15} />
                            </button>
                            <button className="icon-button icon-button--danger" onClick={() => setConfirmingDelete(m.id)} aria-label="Eliminar">
                              <X size={15} />
                            </button>
                          </span>
                        )}
                      </td>
                    </tr>
                  ),
                )}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}
