import { useRef, useState } from 'react'
import { CloudArrowUp, CircleNotch, WarningCircle, CheckCircle, WarningOctagon } from '@phosphor-icons/react'
import type { Manifiesto, ManifiestoEditable } from '../types'
import { uploadManifiesto, updateManifiesto, DuplicateManifiestoError } from '../api'
import ManifiestoFieldsEditor from './ManifiestoFieldsEditor'

interface Props {
  onUploaded: (m: Manifiesto) => void
}

interface PendingResult {
  manifiesto: Manifiesto
  status: 'ok' | 'saving' | 'saved'
}

interface PendingDuplicate {
  file: File
  existingId: number
  fechaExpedicion: string | null
  empresa: string | null
  nuevosCampos: ManifiestoEditable
}

function money(v: number | null) {
  if (v === null || v === undefined) return ''
  return v.toLocaleString('es-CO')
}

export default function UploadPanel({ onUploaded }: Props) {
  const [results, setResults] = useState<PendingResult[]>([])
  const [duplicates, setDuplicates] = useState<PendingDuplicate[]>([])
  const [uploading, setUploading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [dragOver, setDragOver] = useState(false)
  const inputRef = useRef<HTMLInputElement>(null)

  async function handleFiles(files: FileList | null) {
    if (!files || files.length === 0) return
    setUploading(true)
    setError(null)
    for (const file of Array.from(files)) {
      try {
        const manifiesto = await uploadManifiesto(file)
        setResults((prev) => [{ manifiesto, status: 'ok' }, ...prev])
        onUploaded(manifiesto)
      } catch (e) {
        if (e instanceof DuplicateManifiestoError) {
          setDuplicates((prev) => [
            {
              file,
              existingId: e.existingId,
              fechaExpedicion: e.fechaExpedicion,
              empresa: e.empresa,
              nuevosCampos: e.nuevosCampos,
            },
            ...prev,
          ])
        } else {
          setError(`${file.name}: ${(e as Error).message}`)
        }
      }
    }
    setUploading(false)
  }

  async function actualizarDuplicado(dup: PendingDuplicate) {
    setDuplicates((prev) => prev.filter((d) => d.file !== dup.file))
    try {
      const manifiesto = await updateManifiesto(dup.existingId, dup.nuevosCampos)
      setResults((prev) => [{ manifiesto, status: 'saved' }, ...prev])
      onUploaded(manifiesto)
    } catch (e) {
      setError(`${dup.file.name}: ${(e as Error).message}`)
    }
  }

  function descartarDuplicado(dup: PendingDuplicate) {
    setDuplicates((prev) => prev.filter((d) => d.file !== dup.file))
  }

  function updateField(id: number, field: keyof Manifiesto, value: string) {
    setResults((prev) =>
      prev.map((r) => (r.manifiesto.id === id ? { ...r, manifiesto: { ...r.manifiesto, [field]: value } } : r)),
    )
  }

  async function saveEdit(id: number) {
    const result = results.find((r) => r.manifiesto.id === id)
    if (!result) return
    setResults((prev) => prev.map((r) => (r.manifiesto.id === id ? { ...r, status: 'saving' } : r)))
    const saved = await updateManifiesto(id, result.manifiesto)
    setResults((prev) => prev.map((r) => (r.manifiesto.id === id ? { manifiesto: saved, status: 'saved' } : r)))
    onUploaded(saved)
  }

  return (
    <div className="upload-panel">
      <div
        className={`dropzone ${dragOver ? 'dropzone--active' : ''}`}
        onDragOver={(e) => {
          e.preventDefault()
          setDragOver(true)
        }}
        onDragLeave={() => setDragOver(false)}
        onDrop={(e) => {
          e.preventDefault()
          setDragOver(false)
          handleFiles(e.dataTransfer.files)
        }}
        onClick={() => inputRef.current?.click()}
      >
        <input
          ref={inputRef}
          type="file"
          accept="application/pdf,image/jpeg,image/png,image/webp"
          multiple
          hidden
          onChange={(e) => handleFiles(e.target.files)}
        />
        <div className="dropzone__icon">
          <CloudArrowUp size={40} weight="light" />
        </div>
        <p><strong>Toca para subir</strong> o arrastra aquí tus manifiestos (PDF o foto)</p>
        <p className="dropzone__hint">Puedes seleccionar varios a la vez — fotos giradas se corrigen solas</p>
      </div>

      {uploading && (
        <p className="status-line">
          <CircleNotch size={16} className="spin" />
          Procesando documento…
        </p>
      )}
      {error && (
        <p className="status-line status-line--error">
          <WarningCircle size={16} />
          {error}
        </p>
      )}

      {duplicates.length > 0 && (
        <div className="results">
          {duplicates.map((dup) => (
            <div key={dup.file.name + dup.file.lastModified} className="result-card result-card--warning">
              <div className="result-card__header">
                <span>
                  <WarningOctagon size={16} weight="fill" className="warning-icon" /> {dup.file.name}
                </span>
                <span className="badge badge--warning">Posible duplicado</span>
              </div>
              <p className="duplicate-text">
                Ya existe un manifiesto con este número, del {dup.fechaExpedicion ?? 'una fecha desconocida'}
                {dup.empresa ? ` (${dup.empresa})` : ''}. ¿Actualizas ese manifiesto con los datos de este documento,
                o lo dejas como está?
              </p>
              <div className="result-card__footer">
                <button className="secondary-button" onClick={() => descartarDuplicado(dup)}>No cambiar nada</button>
                <button className="primary-button" onClick={() => actualizarDuplicado(dup)}>Actualizar</button>
              </div>
            </div>
          ))}
        </div>
      )}

      {results.length > 0 && (
        <div className="results">
          <h3>Últimos procesados — revisa y corrige si algo quedó mal</h3>
          {results.map(({ manifiesto, status }) => (
            <div key={manifiesto.id} className="result-card">
              <div className="result-card__header">
                <span>{manifiesto.archivo_original}</span>
                <span className={`badge ${status === 'saved' ? 'badge--ok' : ''}`}>
                  {status === 'saved' && <CheckCircle size={12} weight="bold" />}
                  {status === 'saved' ? 'Guardado' : status === 'saving' ? 'Guardando…' : 'Extraído'}
                </span>
              </div>
              <ManifiestoFieldsEditor
                value={manifiesto}
                onChange={(field, value) => updateField(manifiesto.id, field, value)}
              />
              <div className="result-card__footer">
                <span className="tabular">
                  Valor total: ${money(manifiesto.valor_total)} · Anticipo: ${money(manifiesto.valor_anticipo)}
                </span>
                <button className="primary-button" onClick={() => saveEdit(manifiesto.id)}>Guardar cambios</button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
